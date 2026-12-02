# Inventaire avant simplification (2026-12-02)

Principe : un fait n'est jamais écrit par un modèle, il est calculé par du code et testé ; une règle en prose qui peut devenir un test devient un test ; le reste sort de `main` (l'historique git le garde). Ce document décrit l'état d'avant le lot 1 (§ 7) ; seul le lot 1 a été archivé.

Version 2 (02/12, 15:40) : trois erreurs corrigées à la demande de l'utilisateur — graphe recalculé jusqu'à stabilité depuis toutes les racines gardées ; motifs datés lus en entier sauf filtre de date prouvé ; agents `match`, `transferts` (et `veille`) gardés car leurs sorties sont lues par le code. Changements de classe : § 2 bis.

Référence : tag `avant-simplification-2026-12-02` sur `origin/main` = `6bc47ac` (créé localement ; **push du tag refusé** par le proxy git de la session cloud, et l'API GitHub refuse la création de ref : à pousser depuis un poste avec `git push origin avant-simplification-2026-12-02`).
Annexe fichier par fichier : [`inventaire-fichiers.csv`](inventaire-fichiers.csv) (zone, chemin, classe, utilisé par, Ko, dernière modification git, tests).

## 1. Méthode et limites

- **Points d'entrée** : `passage_quotidien`, `aujourdhui`, `aujourdhui_hockeynation`, `police`, `dossier`, `sauvegarde_bronze` ; hooks de `.claude/settings.json` : `rappel_debut`, `deps_cloud` (SessionStart), `heure_paris` (UserPromptSubmit), `garde_push`, `garde_heredoc` (Pre/PostToolUse), `police`, `forme`, `controle` (Stop) ; workflow `sauvegarde.yml` → `sauvegarde_bronze` (`fusion-claude.yml` et `nettoyage-branches.yml` n'appellent aucun script Python) ; `.githooks/pre-commit` → `scan_secrets`, `contexte_budget`, `test_agents` (actif seulement si `core.hooksPath = .githooks`, non réglé dans ce clone).
- **Graphe Python** : AST de chaque `pipelines/**/*.py` ; arête = `import`/`from … import`/`importlib.import_module`, ou chaîne réduite à un chemin `x.py` (appel `subprocess`, `ICI / "x.py"`). Un nom de fichier cité dans un message à l'utilisateur (« lance `python … x.py` ») est noté « commande proposée » et **ne rend pas atteignable**. Docstrings et commentaires ignorés. Imports locaux (dans une fonction) et imports par nom court (`sys.path` vers le dossier, ex. `etudes/`) compris. Parcours jusqu'à stabilité : tout module GARDER, point d'entrée ou racine gardée pour une raison prouvée (« RACINE GARDÉE »), est une racine ; tout ce qu'il importe devient GARDER.
- **SQL** : objets `create [or replace] view|materialized view|function|table|trigger` de `sql/**` découpés par instruction ; un objet est « code » s'il est cité (nom qualifié ou nom court) par un module Python gardé, par un userscript ou par un `cron.schedule`, puis fermeture par les dépendances (corps de la définition). Second niveau : cité par un skill, un agent, `CLAUDE.md`, une config `docs/attentes/**/*.yaml` ou une fiche `docs/fiches/**` (lu par l'agent via `sql.py`), avec ses dépendances.
- **docs/, data/, logo_club/, outputs/** : un fichier est « lu par du code » si un module gardé l'ouvre par son chemin ou par un motif (`glob`) relevé dans le code (le lecteur de chaque motif est cité en § 5.4). Un motif daté (briefs, `fait-*`, `aujourdhui-*`, études…) est **lu en entier** (GARDER) sauf si le code de chacun de ses lecteurs prouve un filtre de date (date du jour, fenêtre) : alors les fichiers d'avant le **18/11/2026** sont ARCHIVER, et la ligne cite le filtre et sa ligne de code.
- **Limites** : analyse statique ; les objets présents en base mais absents de `sql/` ne sont pas inventoriés ; « ARCHIVER » un fichier SQL ne supprime pas l'objet en base (un `drop` séparé est à décider) ; les noms courts d'objets SQL peuvent créer de faux positifs (toujours vers GARDER, jamais vers ARCHIVER) ; dates = dernier commit git, pas date de fichier.

## 2. Totaux par classe

| Classe | Fichiers | Ko |
|---|---|---|
| GARDER | 1092 | 8888 |
| CONVERTIR EN CODE | 71 | 387 |
| ARCHIVER | 571 | 28023 |

Par zone :

| Zone | GARDER | CONVERTIR EN CODE | ARCHIVER |
|---|---|---|---|
| autres | 29 f / 219 Ko | 1 f / 8 Ko | — |
| claude-agents | 9 f / 54 Ko | — | 4 f / 10 Ko |
| claude-config | 3 f / 5 Ko | — | — |
| claude-skills | 319 f / 454 Ko | 6 f / 34 Ko | 10 f / 25 Ko |
| data | 4 f / 1051 Ko | — | 1 f / 5 Ko |
| docs | 158 f / 913 Ko | 64 f / 346 Ko | 50 f / 942 Ko |
| logo_club | — | — | 96 f / 16199 Ko |
| outputs | 266 f / 3633 Ko | — | 377 f / 10638 Ko |
| pipelines | 51 f / 786 Ko | — | 20 f / 151 Ko |
| pipelines-jeu-essai | 16 f / 258 Ko | — | — |
| pipelines-tests | 42 f / 530 Ko | — | 3 f / 12 Ko |
| sql | 195 f / 984 Ko | — | 10 f / 40 Ko |


Lecture : `logo_club/` (96 images, 16 Mo, lu par aucun code ni userscript) fait l'essentiel du volume archivable.

## 2 bis. Changements de classe de la version 2

| Dossier | Avant → après | Fichiers | Ko | Raison (nouvelle colonne « utilisé par ») | Exemples |
|---|---|---|---|---|---|
| `.claude/agents/` | ARCHIVER → GARDER | 3 | 21 | lancé par l'utilisateur en session ; `briefs/<date>-match.md` lu par aujourdhui_sources (MATCH_BRIEF, l. 274), `learnings.md` lu par dossier/police ; lancé par l'utilisateur en session ; `briefs/<jour>-transferts.md` lu par aujourdhui_sources (l. 259) et etat_jour.lien_brief_transferts ; lancé par l | match.md, transferts.md, veille.md |
| `docs/etudes/` | ARCHIVER → GARDER | 8 | 52 | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) ; lu par scan_agent (motif lu en entier, aucun filtre de date) | 2026-11-10-carte-faisabilite.md, 2026-11-10-reussite-cercle-deux-points-v4-amical.md, 2026-11-10-tirs-cercle-deux-points-v4-amical.md, 2026-11-10-trois-points-competence.md … |
| `docs/refonte-v3/` | ARCHIVER → GARDER | 1 | 56 | lu par etude_evenements_basketvibe (motif lu en entier, aucun filtre de date) | etude-evenements-basketvibe.md |
| `docs/regles/` | ARCHIVER → GARDER | 1 | 1 | lu par contexte_budget (motif lu en entier, aucun filtre de date) | budget-dette.json |
| `docs/superpowers/plans/` | ARCHIVER → GARDER | 1 | 5 | lu par scan_agent (motif lu en entier, aucun filtre de date) | 2026-11-10-data-scientist.md |
| `docs/superpowers/specs/` | ARCHIVER → GARDER | 2 | 9 | lu par scan_agent (motif lu en entier, aucun filtre de date) | 2026-11-10-bv-club-roster-design.md, 2026-11-10-data-scientist-design.md |
| `outputs/basketvibe/` | ARCHIVER → GARDER | 19 | 16 | lu par aujourdhui_sources, relier_faits, experiences_deduites, dossier (motif lu en entier, aucun filtre de date) | fait-2026-10-24.md, fait-2026-10-25.md, fait-2026-10-26.md, fait-2026-10-27.md … |
| `outputs/basketvibe/briefs/` | ARCHIVER → GARDER | 95 | 795 | lu par aujourdhui_sources, composition, etat_jour, dossier (motif lu en entier, aucun filtre de date) | 2026-10-16-effectif.md, 2026-10-18-academie.md, 2026-10-18-entrainement.md, 2026-10-18-finances.md … |
| `outputs/hockeynation/` | ARCHIVER → GARDER | 12 | 22 | lu par aujourdhui_hockeynation (motif lu en entier, aucun filtre de date) ; lu par aujourdhui_hockeynation, dossier (motif lu en entier, aucun filtre de date) ; lu par fiche_tactique_hockeynation (motif lu en entier, aucun filtre de date) | aujourdhui-2026-11-06.md, etude-evenements.json, fait-2026-10-23.md, fait-2026-10-24.md … |
| `pipelines/etudes/` | ARCHIVER → GARDER | 3 | 32 | import par etudes.match_engine_2026_12_02 | premier_essai_a_joueurs.py, premier_essai_b_minutes.py, premier_essai_communs.py |

Total : ARCHIVER → GARDER : 145 fichiers.

## 3. pipelines/

### 3.1 Modules (hors tests)

NON ATTEINT = absent du graphe depuis les points d'entrée ; la raison de la classe suit.

| Chemin | Classe | Utilisé par (preuve) | Ko | Modifié |
|---|---|---|---|---|
| `pipelines/agenda_parite.py` | ARCHIVER | NON ATTEINT — parité refonte v2, appelé seulement par recette | 4.4 | 2026-11-30 |
| `pipelines/alertes_parite.py` | ARCHIVER | NON ATTEINT — parité refonte v2, recette | 3.8 | 2026-11-30 |
| `pipelines/cartes_checks.py` | ARCHIVER | NON ATTEINT — cartes de décision (prose), recette | 3.8 | 2026-11-30 |
| `pipelines/cartographe.py` | ARCHIVER | NON ATTEINT — cartes de décision (prose), recette | 3.9 | 2026-11-30 |
| `pipelines/etudes/carte_faisabilite.py` | ARCHIVER | NON ATTEINT — étude ponctuelle déjà rendue dans docs/etudes/, aucun appelant | 30.2 | 2026-11-30 |
| `pipelines/etudes/carte_faisabilite_marche_seuil.py` | ARCHIVER | NON ATTEINT — étude ponctuelle déjà rendue dans docs/etudes/, aucun appelant | 2.9 | 2026-11-30 |
| `pipelines/etudes/premier_essai_c_focus.py` | ARCHIVER | NON ATTEINT — étude ponctuelle déjà rendue dans docs/etudes/, aucun appelant | 12.3 | 2026-11-30 |
| `pipelines/etudes/reussite_cercle_deux_points_v4_amical.py` | ARCHIVER | NON ATTEINT — étude ponctuelle déjà rendue dans docs/etudes/, aucun appelant | 6.6 | 2026-11-30 |
| `pipelines/etudes/tirs_cercle_deux_points_v4_amical.py` | ARCHIVER | NON ATTEINT — étude ponctuelle déjà rendue dans docs/etudes/, aucun appelant | 5.9 | 2026-11-30 |
| `pipelines/etudes/trois_points_competence.py` | ARCHIVER | NON ATTEINT — étude ponctuelle déjà rendue dans docs/etudes/, aucun appelant | 3.8 | 2026-11-30 |
| `pipelines/exports_parite.py` | ARCHIVER | NON ATTEINT — parité refonte v2, recette | 4.1 | 2026-11-30 |
| `pipelines/figer_jeu_essai_hockeynation.py` | ARCHIVER | NON ATTEINT — a figé le jeu d'essai une fois ; le jeu d'essai reste | 1.5 | 2026-11-30 |
| `pipelines/finances_parite.py` | ARCHIVER | NON ATTEINT — parité refonte v2, recette | 2.8 | 2026-11-30 |
| `pipelines/kb_ingest.py` | ARCHIVER | NON ATTEINT — migration refonte v2 (Discord → kb.claim via agent veille), aucun appelant | 5.7 | 2026-11-30 |
| `pipelines/mesure_vues.py` | ARCHIVER | NON ATTEINT — mesure ponctuelle refonte v3 S4, aucun appelant | 2.9 | 2026-11-30 |
| `pipelines/migrer_kb.py` | ARCHIVER | NON ATTEINT — migration ponctuelle refonte v2, importé seulement par kb_ingest | 9.8 | 2026-11-30 |
| `pipelines/palier5_test.py` | ARCHIVER | NON ATTEINT — étude ponctuelle (revue hebdo L3c), seulement test_palier5 | 8.1 | 2026-11-30 |
| `pipelines/preanalyse_matchs_basketvibe.py` | ARCHIVER | NON ATTEINT — pré-analyse ponctuelle, seulement preanalyse_scores | 21.9 | 2026-11-30 |
| `pipelines/preanalyse_scores_basketvibe.py` | ARCHIVER | NON ATTEINT — pré-analyse ponctuelle, seulement son test | 7.3 | 2026-11-30 |
| `pipelines/recette.py` | ARCHIVER | NON ATTEINT — CLAUDE.md « contrôle des jeux » ; doublonne fin_etape (lance 8 tests) + parité v2 | 9.0 | 2026-11-30 |
| `pipelines/aujourdhui.py` | GARDER | point d'entrée | 105.8 | 2026-12-02 |
| `pipelines/aujourdhui_hockeynation.py` | GARDER | point d'entrée | 30.5 | 2026-12-01 |
| `pipelines/aujourdhui_sources.py` | GARDER | import par aujourdhui | 18.1 | 2026-11-30 |
| `pipelines/build_core.py` | GARDER | RACINE GARDÉE — génère les vues core.* depuis docs/attentes/jeux/*.yaml ; contrat_core | 8.0 | 2026-11-30 |
| `pipelines/build_userscripts.py` | GARDER | RACINE GARDÉE — construit userscripts/*.user.js (en-tête des userscripts) ; test_userscripts | 3.4 | 2026-11-30 |
| `pipelines/composition.py` | GARDER | import par que_faire_blocs | 9.5 | 2026-11-30 |
| `pipelines/contexte_budget.py` | GARDER | RACINE GARDÉE — appelé par .githooks/pre-commit (même réserve) ; CLAUDE.md « budget de contexte » | 4.7 | 2026-11-30 |
| `pipelines/contrat_core.py` | GARDER | RACINE GARDÉE — test de contrat des adaptateurs core (le principe : un fait = code testé) | 8.5 | 2026-11-30 |
| `pipelines/controle.py` | GARDER | hook Stop | 14.9 | 2026-11-30 |
| `pipelines/decision.py` | GARDER | import par evaluer_decisions | 12.0 | 2026-11-30 |
| `pipelines/deps_cloud.py` | GARDER | hook SessionStart | 1.2 | 2026-11-30 |
| `pipelines/dossier.py` | GARDER | point d'entrée | 22.3 | 2026-11-30 |
| `pipelines/etat_jour.py` | GARDER | import par aujourdhui | 89.4 | 2026-12-02 |
| `pipelines/etude_evenements_basketvibe.py` | GARDER | RACINE GARDÉE — importé par etudes/match_engine_2026_12_02 (étude du lundi, me_veille) | 15.8 | 2026-11-30 |
| `pipelines/etude_evenements_calculs.py` | GARDER | RACINE GARDÉE — importé par etude_evenements_basketvibe ; test_etude_evenements | 25.5 | 2026-11-30 |
| `pipelines/etude_evenements_hockeynation.py` | GARDER | RACINE GARDÉE — écrit outputs/hockeynation/etude-evenements.json lu par fiche_tactique_hockeynation | 13.2 | 2026-11-30 |
| `pipelines/etudes/match_engine_2026_12_02.py` | GARDER | RACINE GARDÉE — commande citée par me_veille.py (étude du lundi, agent data-scientist) | 10.3 | 2026-12-02 |
| `pipelines/etudes/premier_essai_a_joueurs.py` | GARDER | import par etudes.match_engine_2026_12_02 | 12.4 | 2026-11-30 |
| `pipelines/etudes/premier_essai_b_minutes.py` | GARDER | import par etudes.match_engine_2026_12_02 | 12.5 | 2026-11-30 |
| `pipelines/etudes/premier_essai_communs.py` | GARDER | import par etudes.match_engine_2026_12_02 | 7.0 | 2026-11-30 |
| `pipelines/evaluer_decisions.py` | GARDER | RACINE GARDÉE — commande proposée par aujourdhui.py et etat_jour.py ; yaml basketvibe `prochain: juge` | 9.2 | 2026-11-30 |
| `pipelines/experiences_deduites.py` | GARDER | appel par passage_quotidien | 7.0 | 2026-11-30 |
| `pipelines/export_learnings_md.py` | GARDER | import par dossier | 6.3 | 2026-11-30 |
| `pipelines/fiche_html_hockeynation.py` | GARDER | RACINE GARDÉE — règle utilisateur du 01/12 (fiche publiée) ; skill hockeynation-aujourdhui | 3.9 | 2026-12-01 |
| `pipelines/fiche_tactique_hockeynation.py` | GARDER | RACINE GARDÉE — commande proposée par aujourdhui_hockeynation.py ; règle utilisateur du 01/12 | 31.7 | 2026-11-30 |
| `pipelines/fin_etape.py` | GARDER | RACINE GARDÉE — CLAUDE.md « fin d'étape » : lance tous les pipelines/test_*.py | 3.0 | 2026-11-30 |
| `pipelines/forme.py` | GARDER | hook Stop | 19.4 | 2026-12-01 |
| `pipelines/fraicheur.py` | GARDER | import par aujourdhui | 11.1 | 2026-12-02 |
| `pipelines/fusion_main.py` | GARDER | RACINE GARDÉE — CLAUDE.md « fin d'étape » ; test_fusion_main | 3.1 | 2026-11-30 |
| `pipelines/garde.py` | GARDER | import par dossier | 3.1 | 2026-11-30 |
| `pipelines/garde_heredoc.py` | GARDER | hook PreToolUse | 3.2 | 2026-11-30 |
| `pipelines/garde_push.py` | GARDER | hook Pre/PostToolUse | 2.1 | 2026-11-30 |
| `pipelines/heure_paris.py` | GARDER | hook UserPromptSubmit | 1.6 | 2026-11-30 |
| `pipelines/import_discord.py` | GARDER | RACINE GARDÉE — CLAUDE.md règle 10 (Discord importé en base) ; seul import vers bronze.discord_messages | 6.4 | 2026-11-30 |
| `pipelines/kb.py` | GARDER | import par dossier | 4.1 | 2026-11-30 |
| `pipelines/liens.py` | GARDER | import par aujourdhui_hockeynation | 2.9 | 2026-11-30 |
| `pipelines/match_engine_etat.py` | GARDER | import par fiche_tactique_hockeynation | 50.1 | 2026-12-01 |
| `pipelines/me_veille.py` | GARDER | import par que_faire_blocs | 8.7 | 2026-12-02 |
| `pipelines/mesure_session.py` | GARDER | RACINE GARDÉE — CLAUDE.md règle 7 ; commande proposée par police.py (H5) | 8.4 | 2026-11-30 |
| `pipelines/migrer_learnings.py` | GARDER | import par export_learnings_md | 8.6 | 2026-11-30 |
| `pipelines/passage_quotidien.py` | GARDER | point d'entrée | 36.0 | 2026-12-02 |
| `pipelines/police.py` | GARDER | point d'entrée + hook Stop/SubagentStop | 14.0 | 2026-11-30 |
| `pipelines/que_faire_blocs.py` | GARDER | import par aujourdhui | 62.8 | 2026-12-02 |
| `pipelines/rafraichir_avant_aujourdhui.py` | GARDER | RACINE GARDÉE — skills sixzeroleague-aujourdhui et teamsoccer-aujourdhui | 2.3 | 2026-11-30 |
| `pipelines/rappel_debut.py` | GARDER | hook SessionStart | 3.1 | 2026-11-30 |
| `pipelines/relier_faits.py` | GARDER | import par aujourdhui | 4.4 | 2026-11-30 |
| `pipelines/revue_hebdo.py` | GARDER | appel par aujourdhui | 18.5 | 2026-11-30 |
| `pipelines/sauvegarde_bronze.py` | GARDER | point d'entrée + workflow sauvegarde.yml | 7.5 | 2026-11-30 |
| `pipelines/scan_agent.py` | GARDER | RACINE GARDÉE — contrôle de la transcription data-scientist ; non branché : à appeler par passage_quotidien | 6.3 | 2026-11-30 |
| `pipelines/scan_secrets.py` | GARDER | RACINE GARDÉE — appelé par .githooks/pre-commit (actif seulement si core.hooksPath = .githooks : non réglé dans ce clone) | 1.9 | 2026-11-30 |
| `pipelines/sql.py` | GARDER | import par rafraichir_avant_aujourdhui | 10.3 | 2026-11-30 |

### 3.2 Tests (classe de leurs cibles)

| Chemin | Classe | Utilisé par (preuve) | Ko | Modifié |
|---|---|---|---|---|
| `pipelines/test_migrer_kb.py` | ARCHIVER | teste migrer_kb | 1.9 | 2026-11-30 |
| `pipelines/test_palier5.py` | ARCHIVER | teste palier5_test | 5.1 | 2026-11-30 |
| `pipelines/test_preanalyse_scores_basketvibe.py` | ARCHIVER | teste preanalyse_scores_basketvibe | 5.5 | 2026-11-30 |
| `pipelines/test_agents.py` | GARDER | teste sql | 2.9 | 2026-11-30 |
| `pipelines/test_aujourdhui.py` | GARDER | teste que_faire_blocs, etat_jour, fraicheur, aujourdhui, deps_cloud | 112.2 | 2026-12-02 |
| `pipelines/test_aujourdhui_hockeynation.py` | GARDER | teste aujourdhui_hockeynation, forme | 15.8 | 2026-12-01 |
| `pipelines/test_bv_club_roster.py` | GARDER | teste sql | 3.8 | 2026-11-30 |
| `pipelines/test_composition.py` | GARDER | teste forme, composition | 8.0 | 2026-11-30 |
| `pipelines/test_contexte_budget.py` | GARDER | teste contexte_budget | 1.3 | 2026-11-30 |
| `pipelines/test_controle.py` | GARDER | teste controle | 9.9 | 2026-11-30 |
| `pipelines/test_couverture_captures.py` | GARDER | teste aujourdhui_hockeynation | 5.7 | 2026-11-30 |
| `pipelines/test_decision.py` | GARDER | teste decision | 2.9 | 2026-11-30 |
| `pipelines/test_etat_jour.py` | GARDER | teste etat_jour, forme, que_faire_blocs, aujourdhui, aujourdhui_sources | 101.9 | 2026-12-02 |
| `pipelines/test_etude_evenements.py` | GARDER | teste etude_evenements_calculs | 4.5 | 2026-11-30 |
| `pipelines/test_etude_evenements_hockeynation.py` | GARDER | teste etude_evenements_hockeynation | 3.1 | 2026-11-30 |
| `pipelines/test_evaluer.py` | GARDER | teste evaluer_decisions, garde | 5.5 | 2026-11-30 |
| `pipelines/test_experiences_deduites.py` | GARDER | teste aujourdhui_sources, experiences_deduites | 2.6 | 2026-11-30 |
| `pipelines/test_fiche_tactique_hockeynation.py` | GARDER | teste fiche_tactique_hockeynation | 7.0 | 2026-11-30 |
| `pipelines/test_fiches_forme.py` | GARDER | teste composition, forme, que_faire_blocs | 3.1 | 2026-11-30 |
| `pipelines/test_fin_etape.py` | GARDER | teste fin_etape | 5.1 | 2026-11-30 |
| `pipelines/test_forme.py` | GARDER | teste forme | 9.3 | 2026-12-01 |
| `pipelines/test_fraicheur.py` | GARDER | teste composition, etat_jour, fraicheur | 8.8 | 2026-11-30 |
| `pipelines/test_fstring_compat.py` | GARDER | teste une vue ou un fichier (aucun module importé) | 3.3 | 2026-11-30 |
| `pipelines/test_fusion_main.py` | GARDER | teste fusion_main | 3.6 | 2026-11-30 |
| `pipelines/test_garde_heredoc.py` | GARDER | teste garde_heredoc | 3.1 | 2026-11-30 |
| `pipelines/test_garde_push.py` | GARDER | teste garde_push | 1.5 | 2026-11-30 |
| `pipelines/test_heure_paris.py` | GARDER | teste heure_paris | 1.4 | 2026-11-30 |
| `pipelines/test_liens.py` | GARDER | teste liens, etat_jour, aujourdhui_hockeynation | 3.2 | 2026-11-30 |
| `pipelines/test_match_engine_etat.py` | GARDER | teste match_engine_etat | 11.1 | 2026-12-01 |
| `pipelines/test_me_veille.py` | GARDER | teste me_veille, passage_quotidien, etudes.match_engine_2026_12_02 | 6.5 | 2026-12-02 |
| `pipelines/test_migrer.py` | GARDER | teste export_learnings_md, migrer_learnings | 3.1 | 2026-11-30 |
| `pipelines/test_parite_plan.py` | GARDER | teste que_faire_blocs | 5.6 | 2026-11-30 |
| `pipelines/test_passage_quotidien.py` | GARDER | teste passage_quotidien, etat_jour, aujourdhui, dossier, experiences_deduites | 33.8 | 2026-12-02 |
| `pipelines/test_police.py` | GARDER | teste police | 7.2 | 2026-11-30 |
| `pipelines/test_que_faire_blocs.py` | GARDER | teste forme, que_faire_blocs, etat_jour, aujourdhui | 92.1 | 2026-12-02 |
| `pipelines/test_rappel_debut.py` | GARDER | teste dossier, rappel_debut | 1.5 | 2026-11-30 |
| `pipelines/test_regles_utilisateur.py` | GARDER | teste une vue ou un fichier (aucun module importé) | 2.1 | 2026-11-30 |
| `pipelines/test_relier_faits.py` | GARDER | teste relier_faits | 2.2 | 2026-11-30 |
| `pipelines/test_revue_hebdo.py` | GARDER | teste revue_hebdo | 11.2 | 2026-11-30 |
| `pipelines/test_scan_agent.py` | GARDER | teste scan_agent, etude_evenements_basketvibe | 5.1 | 2026-11-30 |
| `pipelines/test_sql.py` | GARDER | teste sql | 4.9 | 2026-11-30 |
| `pipelines/test_sql_entrainement.py` | GARDER | teste une vue ou un fichier (aucun module importé) | 2.6 | 2026-11-30 |
| `pipelines/test_sql_rafraichir.py` | GARDER | teste une vue ou un fichier (aucun module importé) | 3.7 | 2026-11-30 |
| `pipelines/test_userscripts.py` | GARDER | teste build_userscripts | 4.6 | 2026-11-30 |
| `pipelines/test_vues_lentes.py` | GARDER | teste aujourdhui, que_faire_blocs, heure_paris | 3.6 | 2026-11-30 |

## 4. sql/

### 4.1 Fichiers

| Chemin | Classe | Utilisé par (preuve) | Ko | Modifié |
|---|---|---|---|---|
| `sql/core/004_asof.sql` | ARCHIVER | 0/1 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 1.1 | 2026-11-30 |
| `sql/core/019_avant_soir_fraicheur.sql` | ARCHIVER | 0/1 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 1.7 | 2026-11-30 |
| `sql/gold/061_calendrier_maitre.sql` | ARCHIVER | 0/2 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 8.1 | 2026-11-30 |
| `sql/gold/064_roster_bilan.sql` | ARCHIVER | 0/1 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 2.4 | 2026-11-30 |
| `sql/gold/068_calendrier_maitre.sql` | ARCHIVER | 0/2 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 3.4 | 2026-11-30 |
| `sql/gold/079_daily_alerts_src.sql` | ARCHIVER | 0/1 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 8.5 | 2026-11-30 |
| `sql/kb/003_verdicts.sql` | ARCHIVER | 0/1 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 5.9 | 2026-11-30 |
| `sql/kb/004_ingest.sql` | ARCHIVER | 0/3 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 4.5 | 2026-11-30 |
| `sql/kb/005_curseur_jeu.sql` | ARCHIVER | 0/2 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 2.4 | 2026-11-30 |
| `sql/silver/055_dm_scouted.sql` | ARCHIVER | 0/1 objets cités par du code, une vue, un skill, un agent, une config ou une fiche | 2.3 | 2026-11-30 |
| `sql/adapters/basketvibe.sql` | GARDER | 8/8 objets utilisés par du code (ex. adapt.basketvibe_player_daily ← dépendance de core.player_daily_src) | 19.8 | 2026-11-30 |
| `sql/adapters/derbymanager.sql` | GARDER | 7/7 objets utilisés par du code (ex. adapt.derbymanager_player_daily ← dépendance de core.player_daily_src) | 12.0 | 2026-11-30 |
| `sql/adapters/hardwood.sql` | GARDER | 4/4 objets utilisés par du code (ex. adapt.hardwood_player_daily ← dépendance de core.player_daily_src) | 8.2 | 2026-11-30 |
| `sql/adapters/hockeynation.sql` | GARDER | 9/9 objets utilisés par du code (ex. adapt.hockeynation_player_daily ← dépendance de core.player_daily_src) | 17.2 | 2026-11-30 |
| `sql/adapters/sixzeroleague.sql` | GARDER | 8/8 objets utilisés par du code (ex. adapt.sixzeroleague_player_daily ← dépendance de core.player_daily_src) | 12.6 | 2026-11-30 |
| `sql/adapters/teamsoccer.sql` | GARDER | 9/9 objets utilisés par du code (ex. adapt.teamsoccer_player_daily ← dépendance de core.player_daily_src) | 19.6 | 2026-11-30 |
| `sql/bronze/.gitkeep` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.0 | 2026-11-30 |
| `sql/bronze/001_raw_pages.sql` | GARDER | 4/4 objets utilisés par du code (ex. bronze.raw_pages ← pipelines/sauvegarde_bronze.py) | 3.4 | 2026-11-30 |
| `sql/bronze/002_revoke_authenticated.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.2 | 2026-11-30 |
| `sql/bronze/003_discord_messages.sql` | GARDER | 2/2 objets utilisés par du code (ex. bronze.discord_messages ← pipelines/sauvegarde_bronze.py) | 2.9 | 2026-11-30 |
| `sql/bronze/004_raw_pages_url_hash.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.7 | 2026-11-30 |
| `sql/bronze/005_export_bronze.sql` | GARDER | 2/2 objets utilisés par du code (ex. bronze.export_tokens ← dépendance de public.export_bronze) | 3.7 | 2026-11-30 |
| `sql/bronze/006_raw_pages_hn_api_route.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 1.0 | 2026-12-01 |
| `sql/core/001_core_schema.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.game_params ← pipelines/aujourdhui.py) | 2.4 | 2026-11-30 |
| `sql/core/002_core_views.sql` | GARDER | 10/10 objets utilisés par du code (ex. core.player_daily ← pipelines/contrat_core.py) | 8.7 | 2026-11-30 |
| `sql/core/003_agenda_rule.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.agenda_rule ← pipelines/aujourdhui.py) | 4.6 | 2026-11-30 |
| `sql/core/005_export_rule.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.export_rule ← pipelines/aujourdhui.py) | 5.0 | 2026-11-30 |
| `sql/core/006_alert_rule.sql` | GARDER | 2/2 objets utilisés par du code (ex. core.alert_rule ← pipelines/aujourdhui.py) | 6.3 | 2026-11-30 |
| `sql/core/007_agenda_jour_saison.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 4.2 | 2026-11-30 |
| `sql/core/008_export_rule_4_jeux.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 10.3 | 2026-11-30 |
| `sql/core/009_alert_rule_4_jeux.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 3.9 | 2026-11-30 |
| `sql/core/010_agenda_rule_ts.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 8.1 | 2026-11-30 |
| `sql/core/011_objective_rule.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.objective_rule ← pipelines/aujourdhui.py) | 3.5 | 2026-11-30 |
| `sql/core/012_club_strategy.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.club_strategy ← pipelines/decision.py) | 3.1 | 2026-11-30 |
| `sql/core/013_vues_materialisees.sql` | GARDER | 3/3 objets utilisés par du code (ex. core.player_daily ← pipelines/contrat_core.py) | 3.4 | 2026-11-30 |
| `sql/core/014_rafraichissement.sql` | GARDER | 3/4 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 5.0 | 2026-11-30 |
| `sql/core/015_daily_alerts_materialisee.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.daily_alerts_m ← cron) | 1.4 | 2026-11-30 |
| `sql/core/016_match_objective_materialisee.sql` | GARDER | 2/2 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 2.5 | 2026-11-30 |
| `sql/core/017_daily_alerts_bascule.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 2.9 | 2026-11-30 |
| `sql/core/018_cron_delai.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.rafraichir_si_demande ← cron) | 1.5 | 2026-11-30 |
| `sql/core/020_rafraichir_avant_aujourdhui.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.4 | 2026-11-30 |
| `sql/core/021_export_rule_bv_registre.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_exports_state ← pipelines/aujourdhui.py) | 2.3 | 2026-11-30 |
| `sql/core/022_page_reader.sql` | GARDER | 2/2 objets utilisés par du code (ex. core.page_reader ← dépendance de gold.bv_couverture_pages) | 4.8 | 2026-11-30 |
| `sql/core/023_calendrier_pages.sql` | GARDER | 3/3 objets utilisés par du code (ex. core.calendrier_page ← dépendance de silver.calendrier) | 13.7 | 2026-11-30 |
| `sql/core/024_agenda_rule_decalage_min.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 1.3 | 2026-11-30 |
| `sql/core/025_game_params_vente_academie.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.8 | 2026-11-30 |
| `sql/core/026_engine_version.sql` | GARDER | 1/2 objets utilisés par du code (ex. core.engine_version ← pipelines/revue_hebdo.py) | 3.7 | 2026-11-30 |
| `sql/core/027_engine_version_v3_amical_coupe.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 1.5 | 2026-11-30 |
| `sql/core/028_player_daily_src.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.player_daily_src ← dépendance de core.rafraichir_vues) | 5.1 | 2026-11-30 |
| `sql/core/029_standing_src.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.standing_src ← dépendance de core.rafraichir_vues) | 3.7 | 2026-11-30 |
| `sql/core/030_type_page_et_page_ignore.sql` | GARDER | 2/2 objets utilisés par du code (ex. core.type_page ← dépendance de gold.couverture_pages) | 1.8 | 2026-11-30 |
| `sql/core/031_page_reader_autres_jeux.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 7.9 | 2026-11-30 |
| `sql/core/032_page_reader_lecteurs_gold.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 1.6 | 2026-11-30 |
| `sql/core/033_page_reader_hn_club.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.4 | 2026-11-30 |
| `sql/core/034_rafraichir_garde.sql` | GARDER | 2/2 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 5.3 | 2026-11-30 |
| `sql/core/035_page_meta.sql` | GARDER | 3/3 objets utilisés par du code (ex. core.page_meta ← dépendance de core.rafraichir_vues) | 5.8 | 2026-11-30 |
| `sql/core/036_rafraichir_memoire.sql` | GARDER | 1/1 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 3.6 | 2026-11-30 |
| `sql/core/037_export_rule_bv_30_11.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.7 | 2026-11-30 |
| `sql/core/038_raw_pages_path_status.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.9 | 2026-11-30 |
| `sql/core/039_export_rule_marche_6h.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.2 | 2026-12-01 |
| `sql/core/040_reserve_1_semaine.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.7 | 2026-12-02 |
| `sql/gold/.gitkeep` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.0 | 2026-11-30 |
| `sql/gold/001_bv_gold.sql` | GARDER | 3/6 objets utilisés par du code (ex. gold.bv_position_summary ← pipelines/aujourdhui.py) | 8.5 | 2026-11-30 |
| `sql/gold/002_bv_player_outlook.sql` | GARDER | 4/4 objets utilisés par du code (ex. gold.bv_age_factor ← dépendance de gold.bv_player_outlook) | 8.2 | 2026-11-30 |
| `sql/gold/003_bv_match_report.sql` | GARDER | 3/4 objets utilisés par du code (ex. gold.bv_match_report ← pipelines/revue_hebdo.py) | 7.9 | 2026-11-30 |
| `sql/gold/004_bv_tactics.sql` | GARDER | 3/4 objets utilisés par du code (ex. gold.bv_roster_now ← pipelines/aujourdhui.py) | 9.1 | 2026-11-30 |
| `sql/gold/005_bv_training.sql` | GARDER | 4/5 objets utilisés par du code (ex. gold.bv_level_mult ← dépendance de gold.bv_potential_estimate) | 8.3 | 2026-11-30 |
| `sql/gold/006_bv_transfers.sql` | GARDER | 4/5 objets utilisés par du code (ex. gold.bv_salary_scale ← dépendance de gold.bv_market_candidates) | 8.5 | 2026-11-30 |
| `sql/gold/007_bv_finance.sql` | GARDER | 2/4 objets utilisés par du code (ex. gold.bv_finance_health ← pipelines/aujourdhui.py) | 7.3 | 2026-11-30 |
| `sql/gold/008_bv_agenda.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_agenda ← pipelines/aujourdhui.py) | 5.3 | 2026-11-30 |
| `sql/gold/009_bv_finance_fixes.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.bv_finance_projection ← pipelines/aujourdhui.py) | 4.9 | 2026-11-30 |
| `sql/gold/010_bv_academy.sql` | GARDER | 1/5 objets utilisés par du code (ex. gold.bv_academy_prospects ← pipelines/aujourdhui.py) | 8.1 | 2026-11-30 |
| `sql/gold/011_bv_veille.sql` | GARDER | 0/2 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/basketvibe-tactique/references/03-consignes-par-joueur-pour-tout-le-match.md, dépendance de gold.bv_veille_feed (cité par .claude/skills/basketvibe-tactique/references/03-consignes-par-joueur-pour-tout-le-match.md) | 1.2 | 2026-11-30 |
| `sql/gold/012_bv_daily_alerts.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_daily_alerts ← pipelines/aujourdhui.py) | 2.7 | 2026-11-30 |
| `sql/gold/013_sz_gold.sql` | GARDER | 1/3 objets utilisés par du code (ex. gold.sz_lineup_natural ← dépendance de gold.sz_role_report) | 3.7 | 2026-11-30 |
| `sql/gold/014_sz_cycles.sql` | GARDER | 2/6 objets utilisés par du code (ex. gold.sz_role_report ← dépendance de gold.sz_daily_alerts) | 7.4 | 2026-11-30 |
| `sql/gold/015_sz_agenda.sql` | GARDER | 2/3 objets utilisés par du code (ex. silver.sz_schedule ← dépendance de adapt.sixzeroleague_player_daily) | 8.1 | 2026-11-30 |
| `sql/gold/016_ts_gold.sql` | GARDER | 5/8 objets utilisés par du code (ex. gold.ts_season_calendar ← dépendance de gold.ts_hpc_status) | 10.3 | 2026-11-30 |
| `sql/gold/017_ts_match_report.sql` | GARDER | 0/3 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/jeux/teamsoccer.yaml | 8.8 | 2026-11-30 |
| `sql/gold/018_bv_fixes_2026_10_22.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.bv_finance_projection ← pipelines/aujourdhui.py) | 8.7 | 2026-11-30 |
| `sql/gold/018_ts_agenda.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.ts_agenda ← dépendance de gold.agenda) | 8.8 | 2026-11-30 |
| `sql/gold/019_hn_gold.sql` | GARDER | 6/7 objets utilisés par du code (ex. gold.hn_position_keys ← pipelines/fiche_tactique_hockeynation.py) | 9.9 | 2026-11-30 |
| `sql/gold/019_ts_decision_views.sql` | GARDER | 0/8 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/jeux/teamsoccer.yaml, docs/fiches/teamsoccer/commun.md | 17.0 | 2026-11-30 |
| `sql/gold/020_hn_league_gold.sql` | GARDER | 0/7 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/hockeynation-adversaires/SKILL.md, .claude/skills/hockeynation-compositions-trades/SKILL.md, docs/attentes/jeux/hockeynation.yaml | 19.6 | 2026-11-30 |
| `sql/gold/021_hn_fixes_2026_10_25.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.hn_draft_board ← dépendance de gold.hn_scout_targets) | 3.3 | 2026-11-30 |
| `sql/gold/022_bv_transfer_history.sql` | GARDER | 3/4 objets utilisés par du code (ex. gold.bv_transfer_history ← pipelines/aujourdhui.py) | 5.4 | 2026-11-30 |
| `sql/gold/023_bv_saisie_tactique.sql` | GARDER | 3/3 objets utilisés par du code (ex. gold.bv_saisie_matchs ← dépendance de gold.bv_saisie_adversaires) | 5.4 | 2026-11-30 |
| `sql/gold/024_sz_effectif_vd.sql` | GARDER | 0/2 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/jeux/sixzeroleague.yaml, docs/attentes/tests/sixzeroleague.yaml | 5.0 | 2026-11-30 |
| `sql/gold/025_bv_zone_jouee.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_zone_jouee ← pipelines/revue_hebdo.py) | 1.5 | 2026-11-30 |
| `sql/gold/026_hn_routine.sql` | GARDER | 4/4 objets utilisés par du code (ex. gold.hn_daily_alerts ← dépendance de core.remplir) | 8.0 | 2026-11-30 |
| `sql/gold/027_hn_decisions.sql` | GARDER | 2/5 objets utilisés par du code (ex. gold.hn_potential ← dépendance de gold.hn_player_potential) | 9.7 | 2026-11-30 |
| `sql/gold/028_hn_coach_potential_scout_targets.sql` | GARDER | 2/5 objets utilisés par du code (ex. gold.hn_player_potential ← dépendance de gold.hn_training_plan) | 8.3 | 2026-11-30 |
| `sql/gold/029_hn_scout_coverage_coach_firstseason.sql` | GARDER | 0/3 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/hockeynation-coachs-entrainement/references/07-coachs-et-entrainement-v-a-13-a-a-15-v-b.md, docs/attentes/jeux/hockeynation.yaml, docs/fiches/hockeynation/resume.md | 5.5 | 2026-11-30 |
| `sql/gold/030_hn_scout_board_coach_rules.sql` | GARDER | 5/9 objets utilisés par du code (ex. gold.hn_scout_targets ← pipelines/aujourdhui_hockeynation.py) | 9.7 | 2026-11-30 |
| `sql/gold/031_hn_coach_options_materialized.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/hockeynation-coachs-entrainement/references/07-coachs-et-entrainement-v-a-13-a-a-15-v-b.md | 2.2 | 2026-11-30 |
| `sql/gold/032_hn_scout_liste_declared.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.hn_scout_liste ← pipelines/aujourdhui_hockeynation.py) | 1.9 | 2026-11-30 |
| `sql/gold/033_hn_training_plan.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.hn_training_plan ← pipelines/aujourdhui_hockeynation.py) | 3.1 | 2026-11-30 |
| `sql/gold/034_hn_tactique.sql` | GARDER | 6/8 objets utilisés par du code (ex. silver.hn_lineups ← pipelines/match_engine_etat.py) | 13.0 | 2026-11-30 |
| `sql/gold/035_hn_tactique_v2.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.hn_tactique_rendu ← dépendance de gold.hn_tactique_controle) | 3.6 | 2026-11-30 |
| `sql/gold/036_sz_routine.sql` | GARDER | 0/3 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/sixzeroleague-aujourdhui/SKILL.md, docs/attentes/tests/sixzeroleague.yaml | 5.5 | 2026-11-30 |
| `sql/gold/037_ts_bv_routine.sql` | GARDER | 1/3 objets utilisés par du code (ex. gold.bv_exports_state ← pipelines/aujourdhui.py) | 5.5 | 2026-11-30 |
| `sql/gold/043_hw_gold.sql` | GARDER | 7/11 objets utilisés par du code (ex. gold.hw_player_pos_scores ← dépendance de gold.hw_depth_suggest) | 17.5 | 2026-11-30 |
| `sql/gold/045_hw_notes.sql` | GARDER | 2/3 objets utilisés par du code (ex. gold.hw_depth_suggest ← dépendance de gold.hw_daily_alerts) | 6.3 | 2026-11-30 |
| `sql/gold/046_hw_recrue_fiches.sql` | GARDER | 0/5 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/hardwood-aujourdhui/SKILL.md, docs/fiches/hardwood/academie.md, dépendance de gold.hw_recruit_group_notes (cité par docs/fiches/hardwood/academie.md) | 12.3 | 2026-11-30 |
| `sql/gold/049_dm_gold.sql` | GARDER | 0/9 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/tests/derbymanager.yaml | 9.7 | 2026-11-30 |
| `sql/gold/050_dm_poste_scores.sql` | GARDER | 0/2 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/tests/derbymanager.yaml, docs/fiches/derbymanager/resume.md | 3.8 | 2026-11-30 |
| `sql/gold/051_dm_verdict_entrainement.sql` | GARDER | 0/3 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/tests/derbymanager.yaml, docs/fiches/derbymanager/resume.md | 7.9 | 2026-11-30 |
| `sql/gold/052_bv_league_top_players.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/fiches/basketvibe/resume.md | 1.4 | 2026-11-30 |
| `sql/gold/052_dm_setpieces.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/tests/derbymanager.yaml | 2.1 | 2026-11-30 |
| `sql/gold/053_bv_academy_chat.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/agents/academie.md | 0.8 | 2026-11-30 |
| `sql/gold/054_bv_saisie_entrainement.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_saisie_entrainement ← pipelines/forme.py) | 1.1 | 2026-11-30 |
| `sql/gold/055_sz_saisie_reglages.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/sixzeroleague-aujourdhui/SKILL.md | 1.2 | 2026-11-30 |
| `sql/gold/056_hn_scout_board_sans_gardiens.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.hn_scout_board ← pipelines/aujourdhui_hockeynation.py) | 2.2 | 2026-11-30 |
| `sql/gold/057_sz_agenda_tactique_sequentielle.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/sixzeroleague-aujourdhui/SKILL.md | 3.7 | 2026-11-30 |
| `sql/gold/058_sante_collecte.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.sante_collecte ← pipelines/rappel_debut.py) | 2.8 | 2026-11-30 |
| `sql/gold/059_adversaires.sql` | GARDER | 0/5 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/tests/derbymanager.yaml, docs/attentes/tests/hardwood.yaml, docs/attentes/tests/hockeynation.yaml | 6.9 | 2026-11-30 |
| `sql/gold/060_exports_nouvelles_cles.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/attentes/tests/hockeynation.yaml | 2.6 | 2026-11-30 |
| `sql/gold/062_agenda.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.agenda ← pipelines/aujourdhui.py) | 6.8 | 2026-11-30 |
| `sql/gold/062_dm_saisie_contrats_ecole.sql` | GARDER | 0/3 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/fiches/derbymanager/saisie-et-regles-utilisateur.md | 7.8 | 2026-11-30 |
| `sql/gold/063_exports_state.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.exports_state ← pipelines/controle.py) | 2.7 | 2026-11-30 |
| `sql/gold/065_daily_alerts.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.daily_alerts ← pipelines/aujourdhui.py) | 5.2 | 2026-11-30 |
| `sql/gold/066_finance_health.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.finance_health ← pipelines/aujourdhui.py) | 1.8 | 2026-11-30 |
| `sql/gold/067_bv_finance_projection_saison.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_finance_projection ← pipelines/aujourdhui.py) | 4.3 | 2026-11-30 |
| `sql/gold/069_season_context.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.season_context ← dépendance de gold.match_objective) | 5.4 | 2026-11-30 |
| `sql/gold/070_match_objective.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.match_objective ← pipelines/aujourdhui.py) | 3.2 | 2026-11-30 |
| `sql/gold/071_hw_alerts_perf.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.hw_depth_suggest ← dépendance de gold.hw_daily_alerts) | 5.3 | 2026-11-30 |
| `sql/gold/072_bv_sell_replacement.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_sell_replacement ← pipelines/aujourdhui.py) | 1.9 | 2026-11-30 |
| `sql/gold/073_bv_amical_reglage.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_amical_reglage ← pipelines/aujourdhui.py) | 3.1 | 2026-11-30 |
| `sql/gold/074_bv_zone_jouee_reglages_utilises.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_zone_jouee ← pipelines/revue_hebdo.py) | 2.9 | 2026-11-30 |
| `sql/gold/075_bv_fatigue_avant_match.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_fatigue_avant_match ← pipelines/aujourdhui.py) | 1.7 | 2026-11-30 |
| `sql/gold/076_bv_fatigue_avant_match_sauvegarde.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_fatigue_avant_match ← pipelines/aujourdhui.py) | 1.9 | 2026-11-30 |
| `sql/gold/077_couverture_captures.sql` | GARDER | 3/3 objets utilisés par du code (ex. gold.couverture_captures ← dépendance de gold.bv_captures_manquantes) | 3.5 | 2026-11-30 |
| `sql/gold/078_base_taille.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.base_taille ← pipelines/aujourdhui.py) | 2.3 | 2026-11-30 |
| `sql/gold/080_match_objective_src.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.match_objective_src ← dépendance de gold.match_objective) | 3.9 | 2026-11-30 |
| `sql/gold/081_dm_joueurs.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/fiches/derbymanager/resume.md | 4.7 | 2026-11-30 |
| `sql/gold/082_dm_marche_postes.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/fiches/derbymanager/resume.md | 5.1 | 2026-11-30 |
| `sql/gold/083_base_taille_historique.sql` | GARDER | 3/3 objets utilisés par du code (ex. gold.base_taille ← pipelines/aujourdhui.py) | 5.6 | 2026-11-30 |
| `sql/gold/084_couverture_pages.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.bv_couverture_pages ← pipelines/revue_hebdo.py) | 2.4 | 2026-11-30 |
| `sql/gold/085_bv_etat_jour.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.bv_etat_match ← pipelines/etat_jour.py) | 3.0 | 2026-11-30 |
| `sql/gold/086_bv_agenda_sans_preset_amical.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_agenda ← pipelines/aujourdhui.py) | 5.5 | 2026-11-30 |
| `sql/gold/087_bv_vues_lentes_materialisees.sql` | GARDER | 3/3 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 4.3 | 2026-11-30 |
| `sql/gold/088_bv_sell_replacement_materialisee.sql` | GARDER | 2/2 objets utilisés par du code (ex. core.rafraichir_vues ← pipelines/passage_quotidien.py) | 3.2 | 2026-11-30 |
| `sql/gold/089_bv_sell_minutes_sur_4.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_sell_candidates_src ← dépendance de gold.bv_sell_candidates) | 2.3 | 2026-11-30 |
| `sql/gold/090_hn_lineups_equipe_pro.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.hn_lineups ← pipelines/match_engine_etat.py) | 1.4 | 2026-11-30 |
| `sql/gold/091_hn_sans_trade_center.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.hn_exports_state ← pipelines/aujourdhui_hockeynation.py) | 2.2 | 2026-11-30 |
| `sql/gold/092_bv_exports_state_rapide.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.bv_exports_state ← pipelines/aujourdhui.py) | 1.5 | 2026-11-30 |
| `sql/kb/001_kb.sql` | GARDER | 2/6 objets utilisés par du code (ex. kb.claim ← pipelines/dossier.py) | 7.8 | 2026-11-30 |
| `sql/kb/002_domains.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.kb_domains ← pipelines/kb.py) | 0.6 | 2026-11-30 |
| `sql/learn/001_learn_schema.sql` | GARDER | 5/5 objets utilisés par du code (ex. learn.decision ← pipelines/forme.py) | 4.6 | 2026-11-30 |
| `sql/learn/002_decision_ecrire_https.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.decision_ecrire ← pipelines/decision.py) | 2.4 | 2026-11-30 |
| `sql/learn/002_evaluation.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 1.8 | 2026-11-30 |
| `sql/learn/003_migration.sql` | GARDER | 1/1 objets utilisés par du code (ex. gold.decisions_a_evaluer ← pipelines/aujourdhui.py) | 1.3 | 2026-11-30 |
| `sql/learn/004_evaluer_ecrire_https.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.evaluer_ecrire ← pipelines/evaluer_decisions.py) | 3.3 | 2026-11-30 |
| `sql/learn/004_import_rpc.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.learn_import ← pipelines/migrer_learnings.py) | 1.9 | 2026-11-30 |
| `sql/learn/005_evaluer_reevaluable.sql` | GARDER | 2/2 objets utilisés par du code (ex. gold.decisions_a_evaluer ← pipelines/aujourdhui.py) | 4.2 | 2026-11-30 |
| `sql/learn/005_export_rpc.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.learn_export ← pipelines/garde.py) | 1.6 | 2026-11-30 |
| `sql/learn/006_recidives.sql` | GARDER | 0/3 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/agents/retro.md | 2.2 | 2026-11-30 |
| `sql/learn/007_decision_critere.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.decision_ecrire ← pipelines/decision.py) | 3.4 | 2026-11-30 |
| `sql/silver/.gitkeep` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.0 | 2026-11-30 |
| `sql/silver/001_bv_players.sql` | GARDER | 5/5 objets utilisés par du code (ex. silver.bv_api ← dépendance de silver.bv_standings_weekly) | 4.7 | 2026-11-30 |
| `sql/silver/002_bv_weekly_training.sql` | GARDER | 2/2 objets utilisés par du code (ex. silver.bv_player_weekly ← dépendance de gold.bv_position_summary) | 2.1 | 2026-11-30 |
| `sql/silver/003_bv_matches.sql` | GARDER | 7/7 objets utilisés par du code (ex. silver.bv_api ← dépendance de silver.bv_standings_weekly) | 6.9 | 2026-11-30 |
| `sql/silver/004_bv_match_stats_team.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_match_player_stats ← pipelines/etude_evenements_basketvibe.py) | 1.9 | 2026-11-30 |
| `sql/silver/005_bv_club.sql` | GARDER | 11/11 objets utilisés par du code (ex. silver.bv_transfer_auctions ← dépendance de core.page_reader) | 18.5 | 2026-11-30 |
| `sql/silver/006_bv_player_salary.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_player_salary_weekly ← dépendance de adapt.basketvibe_player_daily) | 1.2 | 2026-11-30 |
| `sql/silver/007_bv_friendlies.sql` | GARDER | 3/4 objets utilisés par du code (ex. gold.bv_match_team_totals ← dépendance de gold.bv_match_report) | 4.6 | 2026-11-30 |
| `sql/silver/008_bv_news.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_news ← dépendance de core.page_reader) | 0.8 | 2026-11-30 |
| `sql/silver/009_bv_week_on_training.sql` | GARDER | 2/2 objets utilisés par du code (ex. silver.bv_player_daily ← pipelines/etude_evenements_basketvibe.py) | 4.0 | 2026-11-30 |
| `sql/silver/010_sz_base.sql` | GARDER | 11/14 objets utilisés par du code (ex. silver.sz_api ← pipelines/dossier.py) | 12.2 | 2026-11-30 |
| `sql/silver/011_sz_matches.sql` | GARDER | 2/4 objets utilisés par du code (ex. silver.sz_match_stats_raw ← dépendance de silver.sz_matches) | 5.3 | 2026-11-30 |
| `sql/silver/012_ts_base.sql` | GARDER | 17/20 objets utilisés par du code (ex. silver.ts_api ← dépendance de silver.ts_matches) | 24.4 | 2026-11-30 |
| `sql/silver/013_ts_match_detail.sql` | GARDER | 1/4 objets utilisés par du code (ex. silver.ts_match_events ← dépendance de gold.ts_daily_alerts) | 6.2 | 2026-11-30 |
| `sql/silver/014_bv_player_salary_api.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_player_salary_weekly ← dépendance de adapt.basketvibe_player_daily) | 2.3 | 2026-11-30 |
| `sql/silver/014_ts_listings_market.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.ts_transfer_listings ← dépendance de adapt.teamsoccer_market_listing) | 2.3 | 2026-11-30 |
| `sql/silver/015_hn_base.sql` | GARDER | 18/22 objets utilisés par du code (ex. silver.hn_lineups ← pipelines/match_engine_etat.py) | 19.7 | 2026-11-30 |
| `sql/silver/016_hn_league.sql` | GARDER | 1/4 objets utilisés par du code (ex. silver.hn_coaches ← dépendance de adapt.hockeynation_staff) | 5.4 | 2026-11-30 |
| `sql/silver/017_hn_trade_chat.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/hockeynation-adversaires/SKILL.md | 1.2 | 2026-11-30 |
| `sql/silver/018_bv_matches_my_result_null.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_matches ← pipelines/etude_evenements_basketvibe.py) | 2.6 | 2026-11-30 |
| `sql/silver/019_hn_games_team_level.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.hn_games ← pipelines/aujourdhui_hockeynation.py) | 2.6 | 2026-11-30 |
| `sql/silver/020_sz_matches_cup_and_day.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.sz_matches ← dépendance de adapt.sixzeroleague_player_daily) | 4.3 | 2026-11-30 |
| `sql/silver/021_hn_fixes_2026_10_25.sql` | GARDER | 2/8 objets utilisés par du code (ex. silver.hn_players ← pipelines/match_engine_etat.py) | 8.9 | 2026-11-30 |
| `sql/silver/022_bv_cup_fixtures.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_fixture_api ← pipelines/aujourdhui.py) | 1.5 | 2026-11-30 |
| `sql/silver/023_hn_trade_offers.sql` | GARDER | 2/2 objets utilisés par du code (ex. silver.hn_trade_offers ← dépendance de gold.hn_daily_alerts) | 2.6 | 2026-11-30 |
| `sql/silver/031_hn_free_coaches_dernier_export.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de .claude/skills/hockeynation-coachs-entrainement/references/05-vues.md | 1.6 | 2026-11-30 |
| `sql/silver/032_hn_coach_potential_dernier_export.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.3 | 2026-11-30 |
| `sql/silver/038_hw_base.sql` | GARDER | 10/11 objets utilisés par du code (ex. silver.hw_pages ← dépendance de silver.hw_standings) | 12.6 | 2026-11-30 |
| `sql/silver/039_hw_base_fixes.sql` | GARDER | 2/2 objets utilisés par du code (ex. silver.hw_player_ids ← dépendance de silver.hw_player_profile) | 2.1 | 2026-11-30 |
| `sql/silver/040_hw_games.sql` | GARDER | 2/3 objets utilisés par du code (ex. silver.hw_games ← dépendance de gold.hw_exports_state) | 6.3 | 2026-11-30 |
| `sql/silver/041_hw_profiles_refs.sql` | GARDER | 5/9 objets utilisés par du code (ex. silver.hw_player_profile ← dépendance de adapt.hardwood_player_daily) | 10.5 | 2026-11-30 |
| `sql/silver/042_hw_player_ids_fix.sql` | GARDER | 2/2 objets utilisés par du code (ex. silver.hw_player_ids ← dépendance de silver.hw_player_profile) | 1.7 | 2026-11-30 |
| `sql/silver/044_hw_coach_market_fix.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.hw_coach_market ← dépendance de gold.hw_coach_board) | 1.7 | 2026-11-30 |
| `sql/silver/047_dm_base.sql` | GARDER | 13/19 objets utilisés par du code (ex. silver.dm_n ← dépendance de silver.dm_squad) | 22.5 | 2026-11-30 |
| `sql/silver/048_dm_base_fixes.sql` | GARDER | 2/4 objets utilisés par du code (ex. silver.dm_training_groups ← dépendance de silver.dm_training) | 4.2 | 2026-11-30 |
| `sql/silver/049_sz_fixtures_historiques.sql` | GARDER | 2/2 objets utilisés par du code (ex. silver.sz_matches ← dépendance de adapt.sixzeroleague_player_daily) | 5.1 | 2026-11-30 |
| `sql/silver/050_hw_pages_cloudflare.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.hw_pages ← dépendance de silver.hw_standings) | 1.1 | 2026-11-30 |
| `sql/silver/051_ts_matches_admin_fantomes.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.ts_matches ← dépendance de adapt.teamsoccer_standing) | 3.5 | 2026-11-30 |
| `sql/silver/052_dm_fixtures_premiere_ligne.sql` | GARDER | 0/1 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/fiches/derbymanager/resume.md | 2.2 | 2026-11-30 |
| `sql/silver/053_dm_scout_youth.sql` | GARDER | 0/2 objets lus par un script ; lus par l'agent via sql.py sur instruction de docs/fiches/derbymanager/saisie-et-regles-utilisateur.md, dépendance de silver.dm_scout_youth (cité par docs/fiches/derbymanager/saisie-et-regles-utilisateur.md) | 3.4 | 2026-11-30 |
| `sql/silver/054_bv_club_roster.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.bv_club_roster ← pipelines/etudes/premier_essai_communs.py) | 5.8 | 2026-11-30 |
| `sql/silver/056_hn_games_team_level_repli.sql` | GARDER | 1/1 objets utilisés par du code (ex. silver.hn_games ← pipelines/aujourdhui_hockeynation.py) | 3.1 | 2026-11-30 |
| `sql/silver/ops_001_role_assistant_ro.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 1.2 | 2026-11-30 |
| `sql/silver/ops_002_payload_at.sql` | GARDER | 1/1 objets utilisés par du code (ex. bronze.payload_at ← pipelines/sql.py) | 0.6 | 2026-11-30 |
| `sql/silver/ops_003_policies_assistant_ro.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.8 | 2026-11-30 |
| `sql/silver/ops_004_ro_select_bronze.sql` | GARDER | migration sans objet créé (alter, grant, cron, données) | 0.4 | 2026-11-30 |
| `sql/silver/ops_005_sql_ro_https.sql` | GARDER | 1/1 objets utilisés par du code (ex. public.sql_ro ← pipelines/contrat_core.py) | 1.7 | 2026-11-30 |

### 4.2 Objets non lus par un script (ni par une vue qui l'est)

| Objet | Type | Défini dans | Statut | Cité par |
|---|---|---|---|---|
| `core.player_daily_asof` | function | 004_asof.sql | aucune référence |  |
| `gold.bv_academy_chat` | view | 053_bv_academy_chat.sql | agent/skill/config/fiche seul | academie.md |
| `gold.bv_academy_curve` | view | 010_bv_academy.sql | agent/skill/config/fiche seul | 02-evolution-de-la-jauge.md) |
| `gold.bv_academy_gauge_projection` | view | 010_bv_academy.sql | agent/skill/config/fiche seul | 02-evolution-de-la-jauge.md |
| `gold.bv_academy_potential_odds` | view | 010_bv_academy.sql | agent/skill/config/fiche seul | 05-4-academie.md |
| `gold.bv_academy_potential_table` | view | 010_bv_academy.sql | agent/skill/config/fiche seul | 05-4-academie.md) |
| `gold.bv_finance_s2_projection` | view | 007_bv_finance.sql | agent/skill/config/fiche seul | regles-decision-basketvibe.yaml |
| `gold.bv_finance_season_rates` | view | 007_bv_finance.sql | agent/skill/config/fiche seul | finances.md |
| `gold.bv_finance_weekly_result` | view | 001_bv_gold.sql | agent/skill/config/fiche seul | 05-lecture-de-nos-donnees.md |
| `gold.bv_league_top_players` | view | 052_bv_league_top_players.sql | py non atteint | carte_faisabilite.py |
| `gold.bv_market_price_known` | view | 006_bv_transfers.sql | agent/skill/config/fiche seul | 07-6-marche-des-transferts.md |
| `gold.bv_match_engine_version` | view | 026_engine_version.sql | aucune référence |  |
| `gold.bv_match_factors_by_result` | view | 003_bv_match_report.sql | agent/skill/config/fiche seul | match.md |
| `gold.bv_match_trends` | view | 001_bv_gold.sql, 007_bv_friendlies.sql | agent/skill/config/fiche seul | 02-1-moteur-de-match-versions-et-calibrage.md |
| `gold.bv_next_opponents` | view | 004_bv_tactics.sql | agent/skill/config/fiche seul | tactique.md |
| `gold.bv_resale_stats` | view | 022_bv_transfer_history.sql | agent/skill/config/fiche seul | basketvibe.yaml |
| `gold.bv_skill_progress_weekly` | view | 001_bv_gold.sql | agent/skill/config/fiche seul | 08-lecture-de-nos-donnees.md |
| `gold.bv_training_options` | view | 005_bv_training.sql | agent/skill/config/fiche seul | regles-decision-basketvibe.yaml |
| `gold.bv_veille_feed` | view | 011_bv_veille.sql | agent/skill/config/fiche seul | 03-consignes-par-joueur-pour-tout-le-match.md |
| `gold.calendrier_fraicheur` | view | 061_calendrier_maitre.sql, 068_calendrier_maitre.sql | aucune référence |  |
| `gold.calendrier_maitre` | view | 061_calendrier_maitre.sql, 068_calendrier_maitre.sql | aucune référence |  |
| `gold.daily_alerts_src` | view | 079_daily_alerts_src.sql | aucune référence |  |
| `gold.dm_adversaires` | view | 059_adversaires.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_contrats` | view | 062_dm_saisie_contrats_ecole.sql | agent/skill/config/fiche seul | saisie-et-regles-utilisateur.md |
| `gold.dm_ecole_scouts` | view | 062_dm_saisie_contrats_ecole.sql | agent/skill/config/fiche seul | saisie-et-regles-utilisateur.md |
| `gold.dm_effectif` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_entrainement` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_entrainement_plan` | view | 051_dm_verdict_entrainement.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_exports_etat` | view | 049_dm_gold.sql | py non atteint | exports_parite.py |
| `gold.dm_finances_bilan` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_joueurs` | view | 081_dm_joueurs.sql | agent/skill/config/fiche seul | resume.md |
| `gold.dm_marche_cibles` | view | 049_dm_gold.sql | aucune référence |  |
| `gold.dm_marche_notes` | view | 050_dm_poste_scores.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_marche_postes` | view | 082_dm_marche_postes.sql | agent/skill/config/fiche seul | resume.md |
| `gold.dm_matchs` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_poste_scores` | view | 050_dm_poste_scores.sql | agent/skill/config/fiche seul | resume.md |
| `gold.dm_prix_reference` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_saisie_squad` | view | 062_dm_saisie_contrats_ecole.sql | agent/skill/config/fiche seul | saisie-et-regles-utilisateur.md |
| `gold.dm_saison_bilan` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_setpieces` | view | 052_dm_setpieces.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_tirs_profil` | view | 049_dm_gold.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.dm_verdict_joueurs` | view | 051_dm_verdict_entrainement.sql | agent/skill/config/fiche seul | derbymanager.yaml |
| `gold.exports_nouvelles_cles` | view | 060_exports_nouvelles_cles.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_adversaires` | view | 059_adversaires.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_buyout_calc` | view | 027_hn_decisions.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_club_compare` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hn_coach_board` | view | 019_hn_gold.sql | agent/skill/config/fiche seul | 05-vues.md |
| `gold.hn_coach_candidats` | view | 030_hn_scout_board_coach_rules.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_coach_options` | view | 027_hn_decisions.sql, 028_hn_coach_potential_scout_targets.sql, 029_hn_scout_coverage_coach_firstseason.sql, 030_hn_scout_board_coach_rules.sql, 031_hn_coach_options_materialized.sql | agent/skill/config/fiche seul | 07-coachs-et-entrainement-v-a-13-a-a-15-v-b.md |
| `gold.hn_coach_pot` | function | 028_hn_coach_potential_scout_targets.sql | agent/skill/config/fiche seul | resume.md) |
| `gold.hn_coach_potential` | view | 028_hn_coach_potential_scout_targets.sql | agent/skill/config/fiche seul | resume.md |
| `gold.hn_coach_specials` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hn_depth_chart` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hn_league_player_fit` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hn_player_progress` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_scout_coverage` | view | 029_hn_scout_coverage_coach_firstseason.sql, 030_hn_scout_board_coach_rules.sql | agent/skill/config/fiche seul | resume.md |
| `gold.hn_scout_priority` | view | 027_hn_decisions.sql, 029_hn_scout_coverage_coach_firstseason.sql, 030_hn_scout_board_coach_rules.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_special_skills` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_tactique_effectif_poste` | view | 034_hn_tactique.sql | agent/skill/config/fiche seul | hockeynation.yaml |
| `gold.hn_tactique_journal` | table | 034_hn_tactique.sql | agent/skill/config/fiche seul | tactique.md |
| `gold.hn_trade_value` | view | 020_hn_league_gold.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hw_adversaires` | view | 059_adversaires.sql | agent/skill/config/fiche seul | hardwood.yaml |
| `gold.hw_effectif` | view | 043_hw_gold.sql | agent/skill/config/fiche seul | hardwood.yaml |
| `gold.hw_player_fit` | view | 043_hw_gold.sql | agent/skill/config/fiche seul | hardwood.yaml |
| `gold.hw_recrue_fiches` | view | 046_hw_recrue_fiches.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hw_recrues_a_ouvrir` | view | 046_hw_recrue_fiches.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.hw_recruit_board` | view | 043_hw_gold.sql | agent/skill/config/fiche seul | 09-tableau-pret.md |
| `gold.hw_recruit_group_notes` | view | 046_hw_recrue_fiches.sql | agent/skill/config/fiche seul | academie.md |
| `gold.hw_roster_notes` | view | 045_hw_notes.sql | agent/skill/config/fiche seul | 10-recrues-en-deux-temps-2026-10-30-sql-gol.md |
| `gold.hw_vd_compare` | view | 043_hw_gold.sql | agent/skill/config/fiche seul | 07-tableaux-prets.md |
| `gold.kpi_recidives` | view | 006_recidives.sql | agent/skill/config/fiche seul | retro.md |
| `gold.roster_bilan` | view | 064_roster_bilan.sql | aucune référence |  |
| `gold.sz_adversaires` | view | 059_adversaires.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_agenda` | view | 015_sz_agenda.sql, 057_sz_agenda_tactique_sequentielle.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.sz_effectif_bilan` | view | 024_sz_effectif_vd.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_exports_state` | view | 036_sz_routine.sql | py non atteint | exports_parite.py |
| `gold.sz_finance_cycles` | view | 014_sz_cycles.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_infrastructure_payback` | view | 013_sz_gold.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_saisie_reglages` | view | 055_sz_saisie_reglages.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.sz_saisie_tactique` | view | 036_sz_routine.sql | agent/skill/config/fiche seul | SKILL.md |
| `gold.sz_slot_options` | view | 013_sz_gold.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_today` | view | 036_sz_routine.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_training_progress` | view | 014_sz_cycles.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.sz_vd_comparatif` | view | 024_sz_effectif_vd.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `gold.ts_academie_verdict` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_adversaires` | view | 059_adversaires.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_capacite_invest` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_effectif_bilan` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_exports_state` | view | 037_ts_bv_routine.sql | py non atteint | exports_parite.py |
| `gold.ts_marche_cibles` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_match_plays` | view | 017_ts_match_report.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_match_report` | view | 017_ts_match_report.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_player_match_ratings` | view | 017_ts_match_report.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_player_progress` | view | 016_ts_gold.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_saisie_composition` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_squad_report` | view | 016_ts_gold.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_stade_choix` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_stadium_payback` | view | 016_ts_gold.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_today` | view | 037_ts_bv_routine.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `gold.ts_vd_comparatif` | view | 019_ts_decision_views.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `kb.ingest_cursor` | table | 001_kb.sql | aucune référence |  |
| `kb.recompute_confidence` | function | 001_kb.sql | py non atteint | migrer_kb.py |
| `kb.support` | table | 001_kb.sql | py non atteint | migrer_kb.py |
| `learn.compter_recidive` | function | 006_recidives.sql | aucune référence |  |
| `learn.error_occurrence` | table | 006_recidives.sql | agent/skill/config/fiche seul | retro.md |
| `public.kb_estimer` | function | 004_ingest.sql, 005_curseur_jeu.sql | py non atteint | kb_ingest.py |
| `public.kb_import` | function | 001_kb.sql, 004_ingest.sql | py non atteint | migrer_kb.py |
| `public.kb_lot` | function | 004_ingest.sql, 005_curseur_jeu.sql | py non atteint | kb_ingest.py |
| `public.kb_verify` | function | 003_verdicts.sql | aucune référence |  |
| `public.rafraichir_avant_soir` | function | 014_rafraichissement.sql, 019_avant_soir_fraicheur.sql | aucune référence |  |
| `silver.bv_discord_messages` | view | 011_bv_veille.sql | agent/skill/config/fiche seul | 03-consignes-par-joueur-pour-tout-le-match.md) |
| `silver.dm_fixtures` | view | 047_dm_base.sql, 052_dm_fixtures_premiere_ligne.sql | agent/skill/config/fiche seul | resume.md |
| `silver.dm_market` | view | 047_dm_base.sql | agent/skill/config/fiche seul | resume.md) |
| `silver.dm_money_flow` | view | 047_dm_base.sql, 048_dm_base_fixes.sql | agent/skill/config/fiche seul | resume.md |
| `silver.dm_player_ids` | view | 048_dm_base_fixes.sql | agent/skill/config/fiche seul | resume.md) |
| `silver.dm_player_tips` | view | 051_dm_verdict_entrainement.sql | agent/skill/config/fiche seul | resume.md |
| `silver.dm_range` | function | 053_dm_scout_youth.sql | agent/skill/config/fiche seul | saisie-et-regles-utilisateur.md) |
| `silver.dm_scout_youth` | view | 053_dm_scout_youth.sql | agent/skill/config/fiche seul | saisie-et-regles-utilisateur.md |
| `silver.dm_scouted` | view | 055_dm_scouted.sql | aucune référence |  |
| `silver.dm_shots` | view | 047_dm_base.sql | agent/skill/config/fiche seul | resume.md |
| `silver.dm_tactic` | view | 047_dm_base.sql | agent/skill/config/fiche seul | resume.md |
| `silver.dm_transfers` | view | 047_dm_base.sql | agent/skill/config/fiche seul | resume.md |
| `silver.hn_club_staff` | view | 016_hn_league.sql | agent/skill/config/fiche seul | SKILL.md |
| `silver.hn_coach_applications` | view | 021_hn_fixes_2026_10_25.sql | agent/skill/config/fiche seul | resume.md |
| `silver.hn_coach_profiles` | view | 016_hn_league.sql | agent/skill/config/fiche seul | SKILL.md) |
| `silver.hn_draft_picks` | view | 015_hn_base.sql | agent/skill/config/fiche seul | SKILL.md |
| `silver.hn_expiring` | view | 015_hn_base.sql | agent/skill/config/fiche seul | 06-vues.md |
| `silver.hn_extension_offers` | view | 021_hn_fixes_2026_10_25.sql | agent/skill/config/fiche seul | commun.md |
| `silver.hn_free_coaches` | view | 015_hn_base.sql, 031_hn_free_coaches_dernier_export.sql | agent/skill/config/fiche seul | 05-vues.md |
| `silver.hn_league_players` | view | 016_hn_league.sql | agent/skill/config/fiche seul | SKILL.md |
| `silver.hn_league_team_ratings` | view | 021_hn_fixes_2026_10_25.sql | aucune référence |  |
| `silver.hn_players_gone` | view | 021_hn_fixes_2026_10_25.sql | aucune référence |  |
| `silver.hn_scout_applications` | view | 021_hn_fixes_2026_10_25.sql | agent/skill/config/fiche seul | resume.md |
| `silver.hn_scouting_assignments` | view | 021_hn_fixes_2026_10_25.sql | agent/skill/config/fiche seul | resume.md |
| `silver.hn_trade_chat` | view | 017_hn_trade_chat.sql | agent/skill/config/fiche seul | SKILL.md |
| `silver.hn_trades` | view | 015_hn_base.sql | agent/skill/config/fiche seul | 05-vues.md |
| `silver.hw_development` | view | 041_hw_profiles_refs.sql | agent/skill/config/fiche seul | hardwood.yaml) |
| `silver.hw_game_box` | view | 040_hw_games.sql | agent/skill/config/fiche seul | 06-lire-un-match-feuille-game-id.md |
| `silver.hw_prospects` | view | 041_hw_profiles_refs.sql | agent/skill/config/fiche seul | academie.md |
| `silver.hw_rankings` | view | 041_hw_profiles_refs.sql | agent/skill/config/fiche seul | resume.md |
| `silver.hw_recruit_page` | view | 046_hw_recrue_fiches.sql | agent/skill/config/fiche seul | academie.md) |
| `silver.hw_recruit_phrases` | view | 046_hw_recrue_fiches.sql | agent/skill/config/fiche seul | academie.md) |
| `silver.hw_ref_scout_phrases` | table | 041_hw_profiles_refs.sql | agent/skill/config/fiche seul | 05-evaluation-du-scout.md |
| `silver.hw_tactics` | view | 038_hw_base.sql | agent/skill/config/fiche seul | 00-introduction.md |
| `silver.sz_match_incidents` | view | 011_sz_matches.sql | agent/skill/config/fiche seul | resume.md |
| `silver.sz_match_players` | view | 011_sz_matches.sql | agent/skill/config/fiche seul | sixzeroleague.yaml |
| `silver.sz_player_cycles` | view | 014_sz_cycles.sql | agent/skill/config/fiche seul | commun.md |
| `silver.sz_role_training` | view | 010_sz_base.sql | agent/skill/config/fiche seul | SKILL.md |
| `silver.sz_tactics` | view | 010_sz_base.sql | agent/skill/config/fiche seul | tactique.md |
| `silver.sz_training_changes` | view | 014_sz_cycles.sql, 010_sz_base.sql | agent/skill/config/fiche seul | effectif.md |
| `silver.ts_depenses_decidees` | table | 019_ts_decision_views.sql | agent/skill/config/fiche seul | commun.md |
| `silver.ts_forum_posts` | view | 012_ts_base.sql | agent/skill/config/fiche seul | teamsoccer.yaml |
| `silver.ts_lineups` | view | 012_ts_base.sql | agent/skill/config/fiche seul | tactique.md |
| `silver.ts_match_pages` | view | 013_ts_match_detail.sql | agent/skill/config/fiche seul | teamsoccer.yaml)) |
| `silver.ts_match_ratings` | view | 013_ts_match_detail.sql | agent/skill/config/fiche seul | teamsoccer.yaml) |
| `silver.ts_match_sectors` | view | 013_ts_match_detail.sql | agent/skill/config/fiche seul | 08-barres-de-secteurs.md |
| `silver.ts_news` | view | 012_ts_base.sql | agent/skill/config/fiche seul | teamsoccer.yaml |

## 5. .claude/, docs/, data/, logo_club/, outputs/

### 5.1 Agents

| Chemin | Classe | Utilisé par (preuve) | Ko | Modifié |
|---|---|---|---|---|
| `.claude/agents/.gitkeep` | ARCHIVER | aucune référence | 0.0 | 2026-11-30 |
| `.claude/agents/decideur.md` | ARCHIVER | lancé par aucun script ; `briefs/<date>-decideur.md` lu seulement par le glob générique de dossier.py (briefs du jour), aucun lecteur nominatif | 5.5 | 2026-11-30 |
| `.claude/agents/retro.md` | ARCHIVER | lancé par aucun script ; `outputs/retro/` lu par aucun code ; écrit de la prose (actives.md) | 2.0 | 2026-11-30 |
| `.claude/agents/synthese.md` | ARCHIVER | lancé par aucun script ; n'écrit pas de fichier lu par le code ; format contrôlé par forme.py | 2.9 | 2026-11-30 |
| `.claude/agents/academie.md` | GARDER | lancé par etat_jour (yaml basketvibe) → passage_quotidien | 6.3 | 2026-11-30 |
| `.claude/agents/analyste.md` | GARDER | lancé par etat_jour (yaml basketvibe) → passage_quotidien | 3.6 | 2026-11-30 |
| `.claude/agents/data-scientist.md` | GARDER | lancé par me_veille (yaml `etude_match_engine`) → passage_quotidien | 5.5 | 2026-11-30 |
| `.claude/agents/entrainement.md` | GARDER | lancé par etat_jour (yaml basketvibe) → passage_quotidien | 4.4 | 2026-11-30 |
| `.claude/agents/match.md` | GARDER | lancé par l'utilisateur en session ; `briefs/<date>-match.md` lu par aujourdhui_sources (MATCH_BRIEF, l. 274), `learnings.md` lu par dossier/police | 7.4 | 2026-11-30 |
| `.claude/agents/police.md` | GARDER | lancé par passage_quotidien.candidats_plan + hook police.py | 6.1 | 2026-11-30 |
| `.claude/agents/tactique.md` | GARDER | lancé par etat_jour (yaml basketvibe, table agents) → passage_quotidien `claude -p --agent` | 6.9 | 2026-11-30 |
| `.claude/agents/transferts.md` | GARDER | lancé par l'utilisateur en session ; `briefs/<jour>-transferts.md` lu par aujourdhui_sources (l. 259) et etat_jour.lien_brief_transferts | 8.9 | 2026-11-30 |
| `.claude/agents/veille.md` | GARDER | lancé par l'utilisateur en session ; `outputs/<jeu>/veille/` lu par dossier.py (l. 173 et 324, connaissance*.md) | 5.0 | 2026-11-30 |

### 5.2 Skills (un dossier par ligne, Ko du dossier)

| Chemin | Classe | Utilisé par (preuve) | Ko | Modifié |
|---|---|---|---|---|
| `.claude/skills/.gitkeep/` | ARCHIVER | aucune référence (CLAUDE.md, agents, pipelines) | 0.0 | 2026-11-30 |
| `.claude/skills/retro-session/` | ARCHIVER | écrit des règles en prose (actives.md) ; agent retro archivé | 1.7 | 2026-11-30 |
| `.claude/skills/synthese-agents/` | ARCHIVER | format déjà contrôlé par forme.py (hook Stop) ; agent synthese archivé | 3.1 | 2026-11-30 |
| `.claude/skills/using-superpowers/` | ARCHIVER | aucune référence (CLAUDE.md, agents, pipelines) | 20.1 | 2026-11-30 |
| `.claude/skills/basketvibe-academie/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 7.9 | 2026-11-30 |
| `.claude/skills/basketvibe-aujourdhui/` | CONVERTIR EN CODE | procédure en prose ; le script existe (aujourdhui.py / aujourdhui_hockeynation.py) : le skill se réduit à « lance le script » ; listé par dossier.py | 3.9 | 2026-11-30 |
| `.claude/skills/basketvibe-communaute/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 22.9 | 2026-11-30 |
| `.claude/skills/basketvibe-economie/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 7.3 | 2026-11-30 |
| `.claude/skills/basketvibe-entrainement/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 8.5 | 2026-11-30 |
| `.claude/skills/basketvibe-joueurs/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 12.7 | 2026-11-30 |
| `.claude/skills/basketvibe-saison/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 10.1 | 2026-11-30 |
| `.claude/skills/basketvibe-tactique/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 16.9 | 2026-11-30 |
| `.claude/skills/basketvibe-transferts/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 6.5 | 2026-11-30 |
| `.claude/skills/brainstorming/` | GARDER | CLAUDE.md règle 13 (décision de l'utilisateur) | 77.6 | 2026-11-30 |
| `.claude/skills/deja-fait/` | CONVERTIR EN CODE | prose ; déjà calculé par aujourdhui_sources.lire_saisies / etat_jour (registre fait-*.md) | 3.7 | 2026-11-30 |
| `.claude/skills/derbymanager-club/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 12.5 | 2026-11-30 |
| `.claude/skills/derbymanager-effectif-entrainement/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 12.5 | 2026-11-30 |
| `.claude/skills/derbymanager-regles/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 10.4 | 2026-11-30 |
| `.claude/skills/derbymanager-tactique/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 14.4 | 2026-11-30 |
| `.claude/skills/hardwood-aujourdhui/` | CONVERTIR EN CODE | procédure en prose ; à remplacer par un script aujourdhui_<jeu>.py sur la vue gold agenda du jeu ; listé par dossier.py | 2.2 | 2026-11-30 |
| `.claude/skills/hardwood-recrutement/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 10.3 | 2026-11-30 |
| `.claude/skills/hardwood-regles/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 10.7 | 2026-11-30 |
| `.claude/skills/hardwood-tactique/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 7.9 | 2026-11-30 |
| `.claude/skills/hockeynation-adversaires/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 4.1 | 2026-11-30 |
| `.claude/skills/hockeynation-aujourdhui/` | CONVERTIR EN CODE | procédure en prose ; le script existe (aujourdhui.py / aujourdhui_hockeynation.py) : le skill se réduit à « lance le script » ; listé par dossier.py | 14.3 | 2026-12-01 |
| `.claude/skills/hockeynation-coachs-entrainement/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 8.0 | 2026-11-30 |
| `.claude/skills/hockeynation-compositions-trades/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 5.5 | 2026-11-30 |
| `.claude/skills/hockeynation-contrats-finances/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 11.5 | 2026-11-30 |
| `.claude/skills/hockeynation-draft-scouting/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 5.2 | 2026-11-30 |
| `.claude/skills/hockeynation-joueurs/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 9.6 | 2026-11-30 |
| `.claude/skills/hockeynation-match-calendrier/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 13.5 | 2026-12-01 |
| `.claude/skills/hockeynation-potentiel-joueurs/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 14.2 | 2026-11-30 |
| `.claude/skills/sixzeroleague-aujourdhui/` | CONVERTIR EN CODE | procédure en prose ; à remplacer par un script aujourdhui_<jeu>.py sur la vue gold agenda du jeu ; listé par dossier.py | 4.6 | 2026-11-30 |
| `.claude/skills/sixzeroleague-club/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 8.7 | 2026-11-30 |
| `.claude/skills/sixzeroleague-communaute/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 12.4 | 2026-11-30 |
| `.claude/skills/sixzeroleague-entrainement/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 8.0 | 2026-11-30 |
| `.claude/skills/sixzeroleague-joueurs/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 12.6 | 2026-11-30 |
| `.claude/skills/sixzeroleague-match/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 13.7 | 2026-11-30 |
| `.claude/skills/teamsoccer-aujourdhui/` | CONVERTIR EN CODE | procédure en prose ; à remplacer par un script aujourdhui_<jeu>.py sur la vue gold agenda du jeu ; listé par dossier.py | 5.0 | 2026-11-30 |
| `.claude/skills/teamsoccer-club/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 9.5 | 2026-11-30 |
| `.claude/skills/teamsoccer-communaute/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 8.8 | 2026-11-30 |
| `.claude/skills/teamsoccer-entrainement/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 11.9 | 2026-11-30 |
| `.claude/skills/teamsoccer-joueurs/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 13.1 | 2026-11-30 |
| `.claude/skills/teamsoccer-match/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 13.5 | 2026-11-30 |
| `.claude/skills/teamsoccer-saison/` | GARDER | règles sourcées du jeu ; lues par dossier.py (glob `{jeu}-*`) et les agents | 7.7 | 2026-11-30 |
| `.claude/skills/verification-before-completion/` | GARDER | CLAUDE.md règle 13 (décision de l'utilisateur) | 3.6 | 2026-11-30 |
| `.claude/skills/writing-plans/` | GARDER | CLAUDE.md règle 13 (décision de l'utilisateur) | 10.1 | 2026-11-30 |

### 5.3 Configuration et reste du dépôt

| Chemin | Classe | Utilisé par (preuve) | Ko | Modifié |
|---|---|---|---|---|
| `.claude/output-styles/silence.md` | GARDER | outputStyle de settings.json | 0.3 | 2026-11-30 |
| `.claude/settings.json` | GARDER | hooks et permissions (points d'entrée des gardes) | 2.7 | 2026-11-30 |
| `.claude/statusline.ps1` | GARDER | statusLine de settings.json | 1.8 | 2026-11-30 |
| `.env.example` | GARDER | racine | 0.3 | 2026-11-30 |
| `.githooks/pre-commit` | GARDER | hook git pre-commit (scan_secrets, contexte_budget, test_agents) | 0.2 | 2026-11-30 |
| `.github/workflows/fusion-claude.yml` | GARDER | workflow GitHub | 0.6 | 2026-12-02 |
| `.github/workflows/nettoyage-branches.yml` | GARDER | workflow GitHub | 1.0 | 2026-11-30 |
| `.github/workflows/sauvegarde.yml` | GARDER | workflow : lance sauvegarde_bronze.py | 3.5 | 2026-11-30 |
| `.gitignore` | GARDER | racine | 0.5 | 2026-11-30 |
| `CLAUDE.md` | CONVERTIR EN CODE | règles globales (voir § 6) | 7.8 | 2026-12-02 |
| `pipelines/.gitkeep` | GARDER | racine | 0.0 | 2026-11-30 |
| `requirements.txt` | GARDER | racine | 0.1 | 2026-11-30 |
| `userscripts/.gitkeep` | GARDER | collecte (inviolable 1) | 0.0 | 2026-11-30 |
| `userscripts/basketvibe.user.js` | GARDER | collecte (inviolable 1) | 22.4 | 2026-11-30 |
| `userscripts/core.js` | GARDER | collecte (inviolable 1) | 19.2 | 2026-11-30 |
| `userscripts/derbymanager.user.js` | GARDER | collecte (inviolable 1) | 23.0 | 2026-11-30 |
| `userscripts/export_discord.py` | GARDER | collecte (inviolable 1) | 13.5 | 2026-11-30 |
| `userscripts/hardwood.user.js` | GARDER | collecte (inviolable 1) | 21.6 | 2026-11-30 |
| `userscripts/hockeynation.user.js` | GARDER | collecte (inviolable 1) | 22.6 | 2026-11-30 |
| `userscripts/jeux/basketvibe.js` | GARDER | collecte (inviolable 1) | 3.0 | 2026-11-30 |
| `userscripts/jeux/derbymanager.js` | GARDER | collecte (inviolable 1) | 3.6 | 2026-11-30 |
| `userscripts/jeux/hardwood.js` | GARDER | collecte (inviolable 1) | 2.3 | 2026-11-30 |
| `userscripts/jeux/hockeynation.js` | GARDER | collecte (inviolable 1) | 3.2 | 2026-11-30 |
| `userscripts/jeux/sixzeroleague.js` | GARDER | collecte (inviolable 1) | 2.0 | 2026-11-30 |
| `userscripts/jeux/teamsoccer.js` | GARDER | collecte (inviolable 1) | 2.2 | 2026-11-30 |
| `userscripts/sixzeroleague.user.js` | GARDER | collecte (inviolable 1) | 21.4 | 2026-11-30 |
| `userscripts/teamsoccer.user.js` | GARDER | collecte (inviolable 1) | 21.5 | 2026-11-30 |
| `userscripts/test/comparer_pagetypes.js` | GARDER | collecte (inviolable 1) | 2.2 | 2026-11-30 |
| `userscripts/test/echantillon_pages.json` | GARDER | collecte (inviolable 1) | 10.7 | 2026-11-30 |
| `userscripts/test/harness.js` | GARDER | collecte (inviolable 1) | 4.3 | 2026-11-30 |
| `userscripts/test/mesure_file.js` | GARDER | collecte (inviolable 1) | 1.0 | 2026-11-30 |
| `userscripts/test/pagetype_avant.js` | GARDER | collecte (inviolable 1) | 3.2 | 2026-11-30 |
| `userscripts/test/scenarios.js` | GARDER | collecte (inviolable 1) | 10.0 | 2026-11-30 |

### 5.4 docs/, data/, logo_club/, outputs/ (groupés par dossier et motif ; détail dans le CSV)

| Dossier / motif | Classe | Utilisé par (preuve) | Fichiers | Ko | Dernière modif |
|---|---|---|---|---|---|
| `data/contexte/HN_contexte.txt` | GARDER | cité par docs/fiches/hockeynation/commun.md et le yaml hockeynation | 1 | 3 | 2026-11-30 |
| `data/last_exports_tracker.json` | ARCHIVER | lu par aucun code | 1 | 5 | 2026-11-30 |
| `data/manual/basketvibe/…` | GARDER | manuel source, cité par les skills (00-introduction) | 2 | 1035 | 2026-11-30 |
| `data/manual/hardwoord/…` | GARDER | manuel source, cité par les skills (00-introduction) | 1 | 12 | 2026-11-30 |
| `docs/attentes/attentes.md` | CONVERTIR EN CODE | règles en prose (voir § 6) | 1 | 13 | 2026-12-01 |
| `docs/attentes/charte-hockeynation.md` | CONVERTIR EN CODE | charte en prose ; aucun lecteur | 1 | 3 | 2026-11-30 |
| `docs/attentes/experiences-amicales-basketvibe.yaml` | GARDER | lu par aujourdhui_sources (motif lu en entier, aucun filtre de date) | 1 | 6 | 2026-11-30 |
| `docs/attentes/gabarit-que-faire-basketvibe.md` | CONVERTIR EN CODE | CLAUDE.md règle 13 ; gabarit déjà porté par que_faire_blocs.py | 1 | 6 | 2026-11-30 |
| `docs/attentes/jeux/…` | GARDER | lu par etat_jour, build_core, dossier (motif lu en entier, aucun filtre de date) | 7 | 76 | 2026-12-02 |
| `docs/attentes/regles-decision-basketvibe.yaml` | CONVERTIR EN CODE | règles de décision ; aucun lecteur | 1 | 24 | 2026-11-30 |
| `docs/attentes/tests/…` | GARDER | lu par forme (motif lu en entier, aucun filtre de date) | 6 | 42 | 2026-11-30 |
| `docs/base/pages-non-lues-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 13 | 2026-11-30 |
| `docs/checklist-basketvibe.md` | CONVERTIR EN CODE | CLAUDE.md carte du dépôt ; checklists en prose, aucun lecteur | 1 | 8 | 2026-11-30 |
| `docs/checklist-derbymanager.md` | CONVERTIR EN CODE | CLAUDE.md carte du dépôt ; checklists en prose, aucun lecteur | 1 | 3 | 2026-11-30 |
| `docs/checklist-hardwood.md` | CONVERTIR EN CODE | CLAUDE.md carte du dépôt ; checklists en prose, aucun lecteur | 1 | 4 | 2026-11-30 |
| `docs/checklist-hockeynation.md` | CONVERTIR EN CODE | CLAUDE.md carte du dépôt ; checklists en prose, aucun lecteur | 1 | 5 | 2026-11-30 |
| `docs/checklist-sixzeroleague.md` | CONVERTIR EN CODE | CLAUDE.md carte du dépôt ; checklists en prose, aucun lecteur | 1 | 6 | 2026-11-30 |
| `docs/checklist-teamsoccer.md` | CONVERTIR EN CODE | CLAUDE.md carte du dépôt ; checklists en prose, aucun lecteur | 1 | 8 | 2026-11-30 |
| `docs/chose-a-DM.txt` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `docs/chose-a-faire-hardwood.txt` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/chose-a-faire.txt` | ARCHIVER | lu par aucun code | 1 | 9 | 2026-11-30 |
| `docs/conception-a-faire.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/conceptions-a-faire.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `docs/couverture/basketvibe.md` | ARCHIVER | lu seulement par recette (non atteint) | 1 | 15 | 2026-11-30 |
| `docs/couverture/derbymanager.md` | ARCHIVER | lu seulement par recette (non atteint) | 1 | 8 | 2026-11-30 |
| `docs/couverture/hardwood.md` | ARCHIVER | lu seulement par recette (non atteint) | 1 | 7 | 2026-11-30 |
| `docs/couverture/hockeynation.md` | ARCHIVER | lu seulement par recette (non atteint) | 1 | 5 | 2026-11-30 |
| `docs/couverture/sixzeroleague.md` | ARCHIVER | lu seulement par recette (non atteint) | 1 | 8 | 2026-11-30 |
| `docs/couverture/teamsoccer.md` | ARCHIVER | lu seulement par recette (non atteint) | 1 | 9 | 2026-11-30 |
| `docs/decisions/cartes/…` | CONVERTIR EN CODE | lues par dossier.py (carte du type) ; seuils et checks en prose | 50 | 233 | 2026-11-30 |
| `docs/decisions/variables.md` | CONVERTIR EN CODE | règle citée par police.py (aveux) ; prose | 1 | 10 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-carte-faisabilite.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 13 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-hockeynation-evenements.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 2 | 4 | 2026-12-01 |
| `docs/etudes/AAAA-MM-JJ-hockeynation-retrait-gardien.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 3 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-inventaire-ingestion.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 7 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-match-engine.md` | GARDER | lu par me_veille, etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 12 | 2026-12-02 |
| `docs/etudes/AAAA-MM-JJ-premier-essai-joueurs-minutes-focus.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 12 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-purge-base.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 11 | 2026-12-02 |
| `docs/etudes/AAAA-MM-JJ-q3-force-victoires.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 10 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-relance-match-engine.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 7 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-retention-base.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 4 | 2026-12-02 |
| `docs/etudes/AAAA-MM-JJ-reussite-cercle-deux-points-v4-amical.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 2 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-tirs-cercle-deux-points-v4-amical.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 3 | 2026-11-30 |
| `docs/etudes/AAAA-MM-JJ-trois-points-competence.md` | GARDER | lu par etat_jour, que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 4 | 2026-11-30 |
| `docs/etudes/demandes-traitees.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/etudes/interdits-t1.txt` | GARDER | lu par scan_agent (motif lu en entier, aucun filtre de date) | 1 | 1 | 2026-11-30 |
| `docs/etudes/match-engine-etat.json` | ARCHIVER | lu par aucun code | 1 | 0 | 2026-12-02 |
| `docs/etudes/test-data-scientist-basketvibe.md` | ARCHIVER | lu par aucun code | 1 | 8 | 2026-11-30 |
| `docs/faq-utilisateur.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `docs/fiches/basketvibe/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 11 | 60 | 2026-12-02 |
| `docs/fiches/basketvibe/…` | GARDER | lu par dossier.py, me_veille.py (section régénérée) ; page des agents | 1 | 5 | 2026-12-02 |
| `docs/fiches/derbymanager/…` | GARDER | lu par dossier.py, me_veille.py (section régénérée) ; page des agents | 1 | 8 | 2026-11-30 |
| `docs/fiches/derbymanager/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 1 | 3 | 2026-11-30 |
| `docs/fiches/grille-match.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/fiches/hardwood/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 2 | 5 | 2026-11-30 |
| `docs/fiches/hardwood/…` | GARDER | lu par dossier.py, me_veille.py (section régénérée) ; page des agents | 1 | 6 | 2026-11-30 |
| `docs/fiches/hockeynation/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 9 | 21 | 2026-11-30 |
| `docs/fiches/hockeynation/…` | GARDER | lu par dossier.py, me_veille.py (section régénérée) ; page des agents | 1 | 14 | 2026-11-30 |
| `docs/fiches/sixzeroleague/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 10 | 37 | 2026-11-30 |
| `docs/fiches/sixzeroleague/…` | GARDER | lu par dossier.py, me_veille.py (section régénérée) ; page des agents | 1 | 8 | 2026-11-30 |
| `docs/fiches/teamsoccer/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 10 | 37 | 2026-11-30 |
| `docs/fiches/teamsoccer/…` | GARDER | lu par dossier.py, me_veille.py (section régénérée) ; page des agents | 1 | 7 | 2026-11-30 |
| `docs/jeux.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `docs/memoire-claude/LISEZMOI.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 0 | 2026-11-30 |
| `docs/memoire-claude/MEMORY.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 5 | 2026-11-30 |
| `docs/memoire-claude/feedback-agents-medium-sonnet.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-amical-compo-test.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-appliquer-veille-sans-valider.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-aucun-flou-noms-et-donnees.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-bv-amical-sans-preview.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-bv-fiche-saisie-complete.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-bv-mes-encheres-vide-si-aucune-enchere.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-bv-preview-ligue-toujours.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-bv-que-faire-complet-reference.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-calendrier-frais-avant-plan.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-carte-variables-coeur.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-compo-du-lendemain.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-confirmer-exports-en-tableau.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-couleurs-et-deux-clubs.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-couts-tokens-un-jeu-a-la-fois.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-decider-et-progresser.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-defaites-agir-fort.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-derbymanager-priorites-intensite-setpieces.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-dm-condition-forme-avant-composition.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-dm-scouts-academie-gratuits.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-dossier-complet-police.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-effectif-questions-vue-gold-systematique.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-format-tactique-parfait.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-hardwood-notes-competences-cles.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hardwood-pas-de-high.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hardwood-recrues-cibles-backups.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-hardwood-tactique-format-ecran.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hardwood-wallace-redshirt.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-4-equipes-format.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-entrainement-sur-gain-pro.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-format-equipes-coachs-scouts.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-jamais-trade-center.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-matchs-scouts-pas-finances.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-tactique-rendu-fixe.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-hn-talents-par-poste.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-hockeynation-modele-reference.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-hockeynation-rendu-tableaux.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-horizon-aujourdhui-demain.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-initiative-multi-jeux.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-ne-pas-redemander.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-ordre-agents.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-output-session-avant-clear.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-pas-de-si-pas-d-impossible-encheres-fin.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-pas-de-temporalite.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-rendu-demain-seulement.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-resultats-en-tableau.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-seulement-ce-qui-est-possible.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-synthese-precise-par-jeu.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-teamsoccer-compo-complete.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-teamsoccer-compo-emplacements.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/feedback-transferts-toujours-proposes.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/feedback-verifier-avant-de-dire.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-base-transferts-bonnes-affaires.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-basketvibe-coupe-quotidienne.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-conception-vues-entrainement-prix.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-derbymanager-etat-04-11.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-derbymanager-recap-31-10.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-derbymanager-reprise-31-10.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-derbymanager.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-hardwood-recrues-cibles-AAAA-MM-JJ.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-hardwood.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-hn-noms-equipes-amicaux.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-hn-potentiel-joueurs.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-hockeynation-cap-s27.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-hook-forme-formats.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-plan-conception-iso-basketvibe.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 1 | 2026-11-30 |
| `docs/memoire-claude/project-reprise-3-jeux-AAAA-MM-JJ.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/project-veille-integrale-autres-jeux.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/memoire-claude/reference-hn-plan-de-jeu-libelles.md` | GARDER | CLAUDE.md règle 11 (copie de la mémoire, décision de l'utilisateur) ; lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/mesures/gain-hebdomadaire.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/ordre-export/basketvibe-entrainement.json` | GARDER | lu par forme (motif lu en entier, aucun filtre de date) | 1 | 0 | 2026-11-30 |
| `docs/plan-basketvibe-100.md` | ARCHIVER | lu par aucun code | 1 | 6 | 2026-11-30 |
| `docs/plan-conception-iso-basketvibe.md` | ARCHIVER | lu par aucun code | 1 | 11 | 2026-11-30 |
| `docs/refonte-v2/journal.md` | ARCHIVER | lu par aucun code | 1 | 28 | 2026-11-30 |
| `docs/refonte-v2/oublis-cartes-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `docs/refonte-v2/plan-reprise.md` | ARCHIVER | lu par aucun code | 1 | 9 | 2026-11-30 |
| `docs/refonte-v2/plan.md` | ARCHIVER | lu par aucun code | 1 | 38 | 2026-11-30 |
| `docs/refonte-v3/conception-5n-que-faire.md` | ARCHIVER | lu par aucun code | 1 | 17 | 2026-11-30 |
| `docs/refonte-v3/diagnostic-boucle-apprentissage.md` | ARCHIVER | lu par aucun code | 1 | 11 | 2026-11-30 |
| `docs/refonte-v3/etude-evenements-basketvibe-sortie.md` | ARCHIVER | lu par aucun code | 1 | 12 | 2026-11-30 |
| `docs/refonte-v3/etude-evenements-basketvibe.md` | GARDER | lu par etude_evenements_basketvibe (motif lu en entier, aucun filtre de date) | 1 | 56 | 2026-11-30 |
| `docs/refonte-v3/inventaire-sources-meilleurs-basketvibe.md` | ARCHIVER | lu par aucun code | 1 | 26 | 2026-11-30 |
| `docs/refonte-v3/journal-aujourdhui.md` | GARDER | lu par aujourdhui, aujourdhui_hockeynation (motif lu en entier, aucun filtre de date) | 1 | 219 | 2026-12-02 |
| `docs/refonte-v3/journal-hockeynation.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/refonte-v3/journal-matchengine.md` | ARCHIVER | lu par aucun code | 1 | 14 | 2026-11-30 |
| `docs/refonte-v3/journal.md` | ARCHIVER | CLAUDE.md (refonte v3) ; remplacé par docs/simplification/ | 1 | 74 | 2026-11-30 |
| `docs/refonte-v3/mesures-s4/…` | ARCHIVER | lu par aucun code | 4 | 9 | 2026-11-30 |
| `docs/refonte-v3/plan-5n-que-faire.md` | GARDER | lu par que_faire_blocs (motif lu en entier, aucun filtre de date) | 1 | 52 | 2026-11-30 |
| `docs/refonte-v3/plan.md` | ARCHIVER | CLAUDE.md (refonte v3) ; remplacé par docs/simplification/ | 1 | 62 | 2026-11-30 |
| `docs/refonte-v3/playbook-basketvibe.md` | GARDER | lu par revue_hebdo (motif lu en entier, aucun filtre de date) | 1 | 42 | 2026-11-30 |
| `docs/refonte-v3/preanalyse-matchs-basketvibe-sortie.md` | ARCHIVER | lu par aucun code | 1 | 9 | 2026-11-30 |
| `docs/refonte-v3/preanalyse-matchs-basketvibe.md` | ARCHIVER | lu par aucun code | 1 | 50 | 2026-11-30 |
| `docs/refonte-v3/preanalyse-scores-basketvibe-sortie.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/regles-utilisateur.md` | CONVERTIR EN CODE | CLAUDE.md règle 14 ; test_regles_utilisateur (clés du yaml) ; voir § 6 | 1 | 13 | 2026-12-02 |
| `docs/regles/actives.md` | CONVERTIR EN CODE | lu par rappel_debut.py ; règles en prose (voir § 6) | 1 | 6 | 2026-12-01 |
| `docs/regles/arbitrages.md` | CONVERTIR EN CODE | CLAUDE.md règle 12 ; arbitrages en prose | 1 | 4 | 2026-11-30 |
| `docs/regles/archive/…` | ARCHIVER | lu par aucun code | 4 | 89 | 2026-11-30 |
| `docs/regles/budget-dette.json` | GARDER | lu par contexte_budget (motif lu en entier, aucun filtre de date) | 1 | 1 | 2026-11-30 |
| `docs/regles/triage.md` | ARCHIVER | lu par migrer_learnings (migration v2) ; classement de l'ancien CLAUDE.md | 1 | 25 | 2026-11-30 |
| `docs/routine-quotidienne.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `docs/sauvegarde-workflow.yml` | ARCHIVER | lu par aucun code | 1 | 4 | 2026-11-30 |
| `docs/sauvegarde.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `docs/simplification/inventaire-fichiers.csv` | ARCHIVER | lu par aucun code | 1 | 195 | 2026-12-02 |
| `docs/simplification/inventaire.md` | ARCHIVER | lu par aucun code | 1 | 140 | 2026-12-02 |
| `docs/superpowers/plans/…` | GARDER | lu par scan_agent (motif lu en entier, aucun filtre de date) | 1 | 5 | 2026-11-30 |
| `docs/superpowers/specs/…` | GARDER | lu par scan_agent (motif lu en entier, aucun filtre de date) | 2 | 9 | 2026-11-30 |
| `logo_club/ben_ahmed_NxN.png` | ARCHIVER | lu par aucun code | 11 | 537 | 2026-11-30 |
| `logo_club/ben_ahmed_filly_NxN.png` | ARCHIVER | lu par aucun code | 11 | 490 | 2026-11-30 |
| `logo_club/ben_ahmed_filly_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1590 | 2026-11-30 |
| `logo_club/ben_ahmed_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1587 | 2026-11-30 |
| `logo_club/chomelix_NxN.png` | ARCHIVER | lu par aucun code | 11 | 465 | 2026-11-30 |
| `logo_club/chomelix_calf_NxN.png` | ARCHIVER | lu par aucun code | 11 | 413 | 2026-11-30 |
| `logo_club/chomelix_calf_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1188 | 2026-11-30 |
| `logo_club/chomelix_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1288 | 2026-11-30 |
| `logo_club/huaraz_NxN.png` | ARCHIVER | lu par aucun code | 11 | 508 | 2026-11-30 |
| `logo_club/huaraz_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1656 | 2026-11-30 |
| `logo_club/martigny_v2_NxN.png` | ARCHIVER | lu par aucun code | 11 | 518 | 2026-11-30 |
| `logo_club/martigny_v2_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1419 | 2026-11-30 |
| `logo_club/mjoifjordur_NxN.png` | ARCHIVER | lu par aucun code | 11 | 508 | 2026-11-30 |
| `logo_club/mjoifjordur_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1572 | 2026-11-30 |
| `logo_club/rojo_v2_NxN.png` | ARCHIVER | lu par aucun code | 11 | 580 | 2026-11-30 |
| `logo_club/rojo_v2_transparent_full.png` | ARCHIVER | lu par aucun code | 1 | 1880 | 2026-11-30 |
| `outputs/analyse-v2-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 13 | 2026-11-30 |
| `outputs/analyse-v2-avis2-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 20 | 2026-11-30 |
| `outputs/basketvibe/.gitkeep` | ARCHIVER | lu par aucun code | 1 | 0 | 2026-11-30 |
| `outputs/basketvibe/aujourdhui-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : passage_quotidien.py : `aujourdhui-{jour}.md` (l. 122) | 7 | 104 | 2026-11-30 |
| `outputs/basketvibe/aujourdhui-AAAA-MM-JJ.md` | GARDER | lu par passage_quotidien | 14 | 268 | 2026-12-02 |
| `outputs/basketvibe/base-indisponible-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 2 | 1 | 2026-11-30 |
| `outputs/basketvibe/briefs/…` | GARDER | lu par aujourdhui_sources, composition, etat_jour, dossier (motif lu en entier, aucun filtre de date) | 137 | 1092 | 2026-12-02 |
| `outputs/basketvibe/controle-saisies-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/basketvibe/discussion-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 7 | 2026-11-30 |
| `outputs/basketvibe/dossier/…` | ARCHIVER | lu par aucun code | 24 | 2 | 2026-11-30 |
| `outputs/basketvibe/dossier/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : police.py : date du jour seulement (l. 161, 168) | 8 | 495 | 2026-11-30 |
| `outputs/basketvibe/dossier/…` | GARDER | lu par police | 16 | 1040 | 2026-12-02 |
| `outputs/basketvibe/exports-a-faire-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/basketvibe/exports-a-faire/…` | GARDER | lu par etat_jour | 3 | 2 | 2026-11-30 |
| `outputs/basketvibe/fait-AAAA-MM-JJ.md` | GARDER | lu par aujourdhui_sources, relier_faits, experiences_deduites, dossier (motif lu en entier, aucun filtre de date) | 27 | 20 | 2026-12-02 |
| `outputs/basketvibe/jugement-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/basketvibe/learnings.md` | GARDER | lu par dossier, police, export_learnings_md, migrer_learnings, match_engine_etat (motif lu en entier, aucun filtre de date) | 1 | 150 | 2026-12-02 |
| `outputs/basketvibe/police-AAAA-MM-JJ-b.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/basketvibe/police-AAAA-MM-JJ-c.md` | ARCHIVER | lu par aucun code | 1 | 4 | 2026-11-30 |
| `outputs/basketvibe/police-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : fenêtre de 14 jours : aujourdhui_sources.lire_refus_police (l. 219-229) ; police.py : date du jour (l. 161, 173) ; etat_jour : dernier fichier | 4 | 12 | 2026-11-30 |
| `outputs/basketvibe/police-AAAA-MM-JJ.md` | GARDER | lu par aujourdhui_sources, etat_jour, police | 12 | 40 | 2026-12-02 |
| `outputs/basketvibe/que-faire-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : passage_quotidien.py : `que-faire-{jour}.md` (l. 617) | 1 | 11 | 2026-11-30 |
| `outputs/basketvibe/que-faire-AAAA-MM-JJ.md` | GARDER | lu par passage_quotidien | 13 | 255 | 2026-12-02 |
| `outputs/basketvibe/resume-session-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/basketvibe/revue-club-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 8 | 2026-11-30 |
| `outputs/basketvibe/revue-hebdo-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : aujourdhui.py : `revue-hebdo-{jour}.md` (l. 1312) | 1 | 4 | 2026-11-30 |
| `outputs/basketvibe/revue-hebdo/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : aujourdhui.py : `revue-hebdo-{jour}.md` (l. 1312) | 1 | 0 | 2026-11-30 |
| `outputs/basketvibe/session-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 2 | 13 | 2026-11-30 |
| `outputs/basketvibe/veille/…` | ARCHIVER | lu par aucun code | 12 | 298 | 2026-11-30 |
| `outputs/basketvibe/veille/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 1 | 41 | 2026-11-30 |
| `outputs/basketvibe/wiki/…` | ARCHIVER | lu par aucun code | 6 | 15 | 2026-11-30 |
| `outputs/derbymanager/briefs/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) ; fiche_tactique_hockeynation : `{jour}-tactique-…` (l. 486, 509) | 6 | 55 | 2026-11-30 |
| `outputs/derbymanager/dossier/…` | ARCHIVER | lu par aucun code | 24 | 6830 | 2026-11-30 |
| `outputs/derbymanager/dossier/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : police.py : date du jour seulement (l. 161, 168) | 16 | 113 | 2026-11-30 |
| `outputs/derbymanager/fait-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) | 5 | 8 | 2026-11-30 |
| `outputs/derbymanager/learnings.md` | GARDER | lu par dossier, police, export_learnings_md, migrer_learnings, match_engine_etat (motif lu en entier, aucun filtre de date) | 1 | 9 | 2026-11-30 |
| `outputs/derbymanager/police-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : fenêtre de 14 jours : aujourdhui_sources.lire_refus_police (l. 219-229) ; police.py : date du jour (l. 161, 173) ; etat_jour : dernier fichier | 2 | 12 | 2026-11-30 |
| `outputs/derbymanager/veille/…` | ARCHIVER | lu par aucun code | 5 | 279 | 2026-11-30 |
| `outputs/derbymanager/veille/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 1 | 91 | 2026-11-30 |
| `outputs/hardwood/briefs/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) ; fiche_tactique_hockeynation : `{jour}-tactique-…` (l. 486, 509) | 3 | 11 | 2026-11-30 |
| `outputs/hardwood/dossier/…` | ARCHIVER | lu par aucun code | 1 | 0 | 2026-11-30 |
| `outputs/hardwood/dossier/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : police.py : date du jour seulement (l. 161, 168) | 1 | 38 | 2026-11-30 |
| `outputs/hardwood/fait-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) | 5 | 4 | 2026-11-30 |
| `outputs/hardwood/learnings.md` | GARDER | lu par dossier, police, export_learnings_md, migrer_learnings, match_engine_etat (motif lu en entier, aucun filtre de date) | 1 | 5 | 2026-11-30 |
| `outputs/hardwood/police-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : fenêtre de 14 jours : aujourdhui_sources.lire_refus_police (l. 219-229) ; police.py : date du jour (l. 161, 173) ; etat_jour : dernier fichier | 1 | 0 | 2026-11-30 |
| `outputs/hardwood/session-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/hardwood/veille/…` | ARCHIVER | lu par aucun code | 2 | 11 | 2026-11-30 |
| `outputs/hardwood/veille/…` | ARCHIVER | lu seulement par migrer_kb (non atteint) | 4 | 68 | 2026-11-30 |
| `outputs/hardwood/veille/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 1 | 3 | 2026-11-30 |
| `outputs/hockeynation/aujourdhui-AAAA-MM-JJ.md` | GARDER | lu par aujourdhui_hockeynation (motif lu en entier, aucun filtre de date) | 4 | 60 | 2026-12-01 |
| `outputs/hockeynation/briefs/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) ; fiche_tactique_hockeynation : `{jour}-tactique-…` (l. 486, 509) | 27 | 421 | 2026-11-30 |
| `outputs/hockeynation/briefs/…` | GARDER | lu par dossier, fiche_tactique_hockeynation | 12 | 132 | 2026-12-01 |
| `outputs/hockeynation/diagnostic-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 7 | 2026-11-30 |
| `outputs/hockeynation/dossier/…` | ARCHIVER | lu par aucun code | 3 | 0 | 2026-11-30 |
| `outputs/hockeynation/dossier/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : police.py : date du jour seulement (l. 161, 168) | 3 | 150 | 2026-11-30 |
| `outputs/hockeynation/etude-evenements.json` | GARDER | lu par fiche_tactique_hockeynation (motif lu en entier, aucun filtre de date) | 1 | 1 | 2026-12-01 |
| `outputs/hockeynation/exports-a-faire-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/hockeynation/exports-a-faire.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/hockeynation/exports-a-faire/…` | ARCHIVER | lu par aucun code | 1 | 10 | 2026-12-01 |
| `outputs/hockeynation/fait-AAAA-MM-JJ.md` | GARDER | lu par aujourdhui_hockeynation, dossier (motif lu en entier, aucun filtre de date) | 12 | 15 | 2026-11-30 |
| `outputs/hockeynation/learnings.md` | GARDER | lu par dossier, police, export_learnings_md, migrer_learnings, match_engine_etat (motif lu en entier, aucun filtre de date) | 1 | 31 | 2026-11-30 |
| `outputs/hockeynation/police-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : fenêtre de 14 jours : aujourdhui_sources.lire_refus_police (l. 219-229) ; police.py : date du jour (l. 161, 173) ; etat_jour : dernier fichier | 1 | 21 | 2026-11-30 |
| `outputs/hockeynation/session-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 3 | 13 | 2026-11-30 |
| `outputs/hockeynation/veille/…` | ARCHIVER | lu par aucun code | 3 | 19 | 2026-11-30 |
| `outputs/hockeynation/veille/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 4 | 164 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-baseline.md` | ARCHIVER | lu par aucun code | 1 | 4 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-basketvibe.md` | ARCHIVER | lu par aucun code | 1 | 6 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-conception-iso.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-multijeux-semaine.md` | ARCHIVER | lu par aucun code | 1 | 5 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-securite.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-session-refonte-0.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/optimisation/AAAA-MM-JJ-soir.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/refonte-v2/parite-agenda.log` | ARCHIVER | lu seulement par agenda_parite, alertes_parite, exports_parite, finances_parite (non atteint) | 1 | 0 | 2026-11-30 |
| `outputs/refonte-v2/parite-alertes.log` | ARCHIVER | lu seulement par agenda_parite, alertes_parite, exports_parite, finances_parite (non atteint) | 1 | 0 | 2026-11-30 |
| `outputs/refonte-v2/parite-exports.log` | ARCHIVER | lu seulement par agenda_parite, alertes_parite, exports_parite, finances_parite (non atteint) | 1 | 0 | 2026-11-30 |
| `outputs/refonte-v2/parite-finances.log` | ARCHIVER | lu seulement par agenda_parite, alertes_parite, exports_parite, finances_parite (non atteint) | 1 | 0 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-base.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-basketvibe.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-bilan-journee.md` | ARCHIVER | lu par aucun code | 1 | 6 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-conception-iso.md` | ARCHIVER | lu par aucun code | 1 | 3 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-hockeynation.md` | ARCHIVER | lu par aucun code | 1 | 1 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-session-cloud.md` | ARCHIVER | lu par aucun code | 1 | 2 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ-soir.md` | ARCHIVER | lu par aucun code | 1 | 6 | 2026-11-30 |
| `outputs/retro/AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 15 | 65 | 2026-12-01 |
| `outputs/sixzeroleague/briefs/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) ; fiche_tactique_hockeynation : `{jour}-tactique-…` (l. 486, 509) | 46 | 383 | 2026-11-30 |
| `outputs/sixzeroleague/dossier/…` | ARCHIVER | lu par aucun code | 5 | 0 | 2026-11-30 |
| `outputs/sixzeroleague/dossier/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : police.py : date du jour seulement (l. 161, 168) | 5 | 322 | 2026-11-30 |
| `outputs/sixzeroleague/fait-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) | 12 | 8 | 2026-11-30 |
| `outputs/sixzeroleague/learnings.md` | GARDER | lu par dossier, police, export_learnings_md, migrer_learnings, match_engine_etat (motif lu en entier, aucun filtre de date) | 1 | 67 | 2026-11-30 |
| `outputs/sixzeroleague/police-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : fenêtre de 14 jours : aujourdhui_sources.lire_refus_police (l. 219-229) ; police.py : date du jour (l. 161, 173) ; etat_jour : dernier fichier | 3 | 3 | 2026-11-30 |
| `outputs/sixzeroleague/session-AAAA-MM-JJ.md` | ARCHIVER | lu par aucun code | 2 | 9 | 2026-11-30 |
| `outputs/sixzeroleague/veille/…` | ARCHIVER | lu par aucun code | 6 | 65 | 2026-11-30 |
| `outputs/sixzeroleague/veille/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 1 | 57 | 2026-11-30 |
| `outputs/sixzeroleague/wiki/…` | ARCHIVER | lu par aucun code | 5 | 17 | 2026-11-30 |
| `outputs/teamsoccer/briefs/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) ; fiche_tactique_hockeynation : `{jour}-tactique-…` (l. 486, 509) | 40 | 393 | 2026-11-30 |
| `outputs/teamsoccer/dossier/…` | ARCHIVER | lu par aucun code | 2 | 0 | 2026-11-30 |
| `outputs/teamsoccer/dossier/…` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : police.py : date du jour seulement (l. 161, 168) | 2 | 159 | 2026-11-30 |
| `outputs/teamsoccer/fait-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : dossier.py ne lit que la date du dossier (l. 264, 265, 371, 378 : `{a.date}-*.md`, `fait-{a.date}.md`) | 8 | 8 | 2026-11-30 |
| `outputs/teamsoccer/learnings.md` | GARDER | lu par dossier, police, export_learnings_md, migrer_learnings, match_engine_etat (motif lu en entier, aucun filtre de date) | 1 | 60 | 2026-11-30 |
| `outputs/teamsoccer/police-AAAA-MM-JJ.md` | ARCHIVER | daté < 2026-11-18 ; filtre prouvé : fenêtre de 14 jours : aujourdhui_sources.lire_refus_police (l. 219-229) ; police.py : date du jour (l. 161, 173) ; etat_jour : dernier fichier | 1 | 15 | 2026-11-30 |
| `outputs/teamsoccer/veille/…` | ARCHIVER | lu par aucun code | 3 | 27 | 2026-11-30 |
| `outputs/teamsoccer/veille/…` | GARDER | lu par dossier (motif lu en entier, aucun filtre de date) | 1 | 32 | 2026-11-30 |
| `outputs/teamsoccer/wiki/…` | ARCHIVER | lu par aucun code | 5 | 19 | 2026-11-30 |

## 6. Règles en prose

Statuts : **garantie** (code ou test qui la fait respecter, nommé) · **convertible** (test à écrire, nommé) · **obsolète** · **décision** (choix de l'utilisateur, non testable, à garder en une ligne).
Classe d'une règle : GARDER = reste écrite (décision) ; CONVERTIR EN CODE = un test ou un code à écrire, puis la ligne de prose sort ; ARCHIVER = la ligne de prose sort de main (déjà garantie ou obsolète), le code reste.
Les tests cités sont des fonctions `yield "<cas>", condition` des fichiers `pipelines/test_*.py` ; « à vérifier » = la présence du mot dans le test est prouvée, pas que le cas couvre toute la règle.

### 6.1 CLAUDE.md

| Règle | Statut | Preuve ou test à écrire | Classe |
|---|---|---|---|
| I1 collecte passive, jamais de robot | convertible | test `test_collecte_passive` : aucun `pipelines/*.py` n'ouvre d'URL d'un jeu (requests/urllib/httpx hors Supabase et GitHub) ; userscripts : seul `rpc/ingest_raw_pages` en POST (test_userscripts à étendre) | CONVERTIR EN CODE |
| I2 jamais d'achat, vente, enchère sans accord écrit | décision | aucun code ne parle à un jeu (même test que I1) ; la règle reste | GARDER |
| I3 horizon = aujourd'hui | garantie | `controle.py` contrôle f (colonne Action), test_controle (cas « demain ») ; heure : hook `heure_paris.py`, test_heure_paris. L'exception transferts reste une décision | ARCHIVER (sauf la phrase transferts : GARDER) |
| I4 tout chiffre vient d'une requête du tour ; résultat = `my_result` | garantie en partie | `controle.py` c (tableau chiffré sans source) ; reste : test « aucune vue gold de résultat ne lit le score brut » (`test_sql` à étendre sur `my_result`/`is_mine`) | CONVERTIR EN CODE |
| I5 je tranche, pas de question oui/non | garantie | `controle.py` d, test_controle (« veux-tu », « oui ou non ») | ARCHIVER |
| I6 gros transfert : dossier puis police | garantie | `police.py` H1/H2 (hook Stop/SubagentStop), `SEUIL_GROS_MONTANT`, test_police ; `passage_quotidien.candidats_plan`, test_passage_quotidien | ARCHIVER |
| I7 un jeu par session, `/clear`, rétro, mesure_session | décision (geste de session) | non testable par du code de dépôt ; la partie « proposer retro » devient obsolète si l'agent retro est archivé | GARDER (réduite à « /clear après commit ») |
| I8 une modification = un commit ; Write, jamais heredoc | garantie (heredoc) / convertible (commit) | heredoc : `garde_heredoc.py` (PreToolUse) + `controle.py` i, test_garde_heredoc, test_controle ; commit : test dans `fin_etape.py` « `git status --porcelain` vide à la fin » | CONVERTIR EN CODE |
| I9 rappel de modèle avant conception | garantie | `controle.py` a, test_controle (`/model`) | ARCHIVER |
| I10 secrets dans `.env` | garantie si le hook git est actif | `scan_secrets.py` appelé par `.githooks/pre-commit`, actif seulement si `core.hooksPath = .githooks` (non réglé dans ce clone, aucun script ne le règle) : le régler dans `deps_cloud.py`/`rappel_debut.py` ou appeler `scan_secrets` depuis `fin_etape.py` + test | CONVERTIR EN CODE |
| I11 mémoire copiée dans `docs/memoire-claude/` | décision | aucun code ; la mémoire cloud de Claude Code existe désormais côté serveur : à reconfirmer | GARDER |
| I12 conflit entre règles, arbitrages | obsolète | n'a d'objet que tant qu'il y a plusieurs fichiers de prose | ARCHIVER |
| I13 brainstorming, vérification, gabarit, voie courte | décision | gabarit déjà porté par `que_faire_blocs.py` (test_que_faire_blocs) ; le reste est un processus | GARDER |
| I14 lire et compléter `docs/regles-utilisateur.md` | garantie en partie | test_regles_utilisateur (chaque clé citée existe dans le yaml) | GARDER |
| Rendu : un tableau par jeu, pastilles, catégories fixes, pas de « rien à faire » | garantie | `forme.py` format `plan`, test_forme | ARCHIVER |
| Rendu : saisie complète poste par poste, ordre de l'écran | garantie | `forme.py` (tactique PG→C, entrainement selon `docs/ordre-export/`, ts-compo, hn-effectif), test_forme | ARCHIVER |
| Rendu : réponse de conception ≤ 5 lignes, aucun identifiant interne | garantie, seuil divergent | `controle.py` e bloque à **15** lignes, CLAUDE.md dit 5 : aligner le seuil dans `controle.py` + cas de test | CONVERTIR EN CODE |
| Rendu : aucun texte entre outils, réponse ≤ 5 lignes | décision | output style « Silence » (`.claude/settings.json`) ; non testé | GARDER |
| Rendu : plafond d'appels, Sonnet/medium en exécution, Opus en conception | décision | réglage de session, aucun code | GARDER |
| Agents : types propres, jamais general-purpose | garantie | `controle.py` h, test_controle | ARCHIVER |
| Agents : un agent seulement si export plus récent ; 3 par passage ; 20 par semaine | garantie en partie | fraîcheur : `fraicheur.py`, test_fraicheur ; plafond 3 : `etat_jour.agents_a_lancer`, test_etat_jour (« plafond de 3 agents d'analyse ») ; **20 par semaine : aucun code trouvé** → test à écrire | CONVERTIR EN CODE |
| Agents : défaite de ligue/coupe → analyste, jamais un amical | garantie en partie | table `agents` du yaml basketvibe (analyste pour `genre: ligue|coupe` seulement), lue par `etat_jour` ; cas de test « amical perdu ne lance pas analyste » à ajouter | CONVERTIR EN CODE |
| Agents : `synthese` pour assembler deux briefs | obsolète | agent synthese archivé ; format garanti par `forme.py` | ARCHIVER |
| Agents : data-scientist le lundi sur déclencheur, 1 par jour | garantie | `me_veille.py`, test_me_veille | ARCHIVER |
| Agents : medium + Sonnet | décision | réglage de session | GARDER |
| Un tableau de données = une vue gold et une requête, zéro agent | décision (c'est le principe de la simplification) | — | GARDER |
| Carte du dépôt, Commandes | obsolète après simplification | à régénérer depuis l'inventaire | ARCHIVER |

### 6.2 docs/regles/actives.md

| Règle | Statut | Preuve ou test à écrire | Classe |
|---|---|---|---|
| N38 plan non fiable → aucune décision | garantie en partie | test_passage_quotidien « rendu : plan non fiable dit en clair » ; manque : « aucune ligne de décision quand une requête échoue » dans `aujourdhui.py` (test_aujourdhui à étendre) | CONVERTIR EN CODE |
| N39 plafond de revente = comparables du même âge | garantie | `etat_jour.enchere_max` (plafond = médiane de la tranche), test_etat_jour (« plafonds … médianes, 02/12 ») ; tranche d'âge 16-17 vs 19 : à vérifier dans la vue | CONVERTIR EN CODE |
| N40 deux briefs contradictoires → je tranche par la base | obsolète | `decideur`/`synthese` archivés ; le plan est calculé par `aujourdhui.py` | ARCHIVER |
| N41 enchère ou vente < 2 h vérifiée en premier | convertible | test « échéance < 2 h en tête du plan » dans test_aujourdhui (aucun cas trouvé pour les transferts ; test_etat_jour « à 2 h du verrou » ne porte que sur les matchs) | CONVERTIR EN CODE |
| N34 export arrivé après un brief → relancer l'agent | garantie | `passage_quotidien --relance` + `fraicheur.py`, test_passage_quotidien | ARCHIVER |
| N37 agent sans Bash → la session commite | garantie | `passage_quotidien.commit_push` | ARCHIVER |
| N25 « lancé/fait » seulement si l'outil a rendu | garantie en partie | `etat_jour.py` (état des événements), `controle.py` k (registre) ; test_controle | ARCHIVER |
| N26 vente > 250 000 → dossier + police | garantie | `police.py` H1/H2 couvre « achat, vente ou enchère », test_police | ARCHIVER |
| N27 verdict académie cite la règle ou le skill | garantie | `etat_jour` seuil `academie_signature` (« seuil décidé par Claude le 18/11 »), test_aujourdhui | ARCHIVER |
| N28 « fait / pas fait », âge, prix → `max(captured_at)` du tour | garantie en partie | `gold.bv_exports_state` lu par `aujourdhui.py`/`fraicheur.py`, test_fraicheur ; en session libre : non contrôlé (« hook à écrire ») | CONVERTIR EN CODE |
| N29 plafond d'enchère → prix lu le jour même | garantie | `fraicheur.MARCHE_MAX_H = 6`, `fraicheur.sans_transferts`, test_aujourdhui (« Marché de 12 h : ni Acheter ni Enchère ») | ARCHIVER |
| N30 fichier cité → lu dans le tour | convertible | `liens.py` (liens complets, test_liens) ; la lecture elle-même : contrôle dans `controle.py` (Read du chemin cité dans la session) | CONVERTIR EN CODE |
| N31 brief tactique : fatigue > 20 : 0 min, 40 lignes | obsolète en partie | fatigue : règle du 25/11 (signal à 22, `etat_jour.controle_fatigue`, test_etat_jour) la remplace ; 40 lignes : test_que_faire_blocs | ARCHIVER |
| N32 contredire une thèse → la vérifier par requête | décision de méthode, non testable | — | ARCHIVER |
| N33 transfert expliqué en 3 lignes | convertible | cas `forme.py` (ligne de transfert : joueur, prix, geste) | CONVERTIR EN CODE |
| N19 invite d'autorisation → lire la config ; jamais élargir settings.json | décision | — | GARDER |
| N21 commit sans heredoc | garantie | `garde_heredoc.py`, test_garde_heredoc | ARCHIVER |
| N22 plafond/RPC : `count(*)` avant ; YAML/JSON parsé | convertible | YAML/JSON : test qui parse tous les `docs/attentes/**/*.yaml` et `*.json` du dépôt | CONVERTIR EN CODE |
| N24 `fin_etape` en échec → lire toute la sortie | garantie | `fin_etape.py`, test_fin_etape | ARCHIVER |
| N15 « export à refaire » → `max(captured_at)` | garantie | `gold.bv_exports_state` + `fraicheur.py`, test_fraicheur, test_etat_jour | ARCHIVER |
| N17 série → comptée par requête | garantie (plan) | `aujourdhui.py` (test_aujourdhui « série ») ; hors plan : non contrôlé | ARCHIVER |
| N13 hook rejette → corriger seulement la ligne fautive | décision de méthode | — | ARCHIVER |
| N4 saisie de ligue → aperçu d'abord | garantie | `fraicheur.py` (aperçu < 24 h), test_fraicheur | ARCHIVER |
| N5 plan → `gold.bv_exports_state` | garantie | `aujourdhui.py`, test_que_faire_blocs | ARCHIVER |
| N6 règle proposée : « BasketVibe seulement » ou « tous les jeux » | obsolète | plus de règles en prose après simplification | ARCHIVER |
| N8 rappel du plafond d'appels ; commit avant la réponse | décision / convertible | commit : même test que I8 | CONVERTIR EN CODE |
| K1 français, court, règle sourcée | décision | — | GARDER |
| K5 `/clear` après commit | décision | même ligne que I7 | GARDER |
| K6 donnée en base → la lire, sinon « fais l'export Y » | garantie (plan) | `police.py` aveux (« il me manque » sans « cherché dans »), test_police | ARCHIVER |
| K7 consigne appliquée sauf preuve | décision | — | GARDER |
| K10 conseil échoué deux fois → réécrit | convertible | `learn.lesson` / `evaluer_decisions.py` : test « deux échecs du même C-nnn → statut réécrire » (test_evaluer à étendre) | CONVERTIR EN CODE |
| S3 défaite → analyste ; amical → test jugé | garantie en partie | voir ligne Agents de 6.1 | CONVERTIR EN CODE |
| S4 police > 3 min ou 12 appels → partielle | garantie (agent) | consigne de `.claude/agents/police.md` ; timeout `lancer_agent(timeout_min=5)` | ARCHIVER |
| S5 « mon équipe » = besoin de mon effectif | décision | — | GARDER |
| E6 « absent » → requête bronze + sources | garantie | `controle.py` j cité par la règle (lettre j absente du docstring actuel de controle.py : à vérifier), `police.py` aveux | CONVERTIR EN CODE |
| E7 plan → calendrier < 12 h et `fait-…` | garantie | `fraicheur.py`, `aujourdhui_sources.lire_saisies`, test_aujourdhui | ARCHIVER |
| E8 achat → `capacite_invest` couvre le prix | garantie | `etat_jour` ligne de priorité (test_etat_jour « somme des plafonds > capacité ») | ARCHIVER |

### 6.3 docs/attentes/attentes.md

| Règle | Statut | Preuve ou test à écrire | Classe |
|---|---|---|---|
| R-1 aujourd'hui seulement | garantie | `controle.py` f, test_controle | ARCHIVER |
| R-2 des actions, pas des alertes | garantie en partie | `forme.py` plan ; test « chaque ligne commence par un verbe d'action » à ajouter | CONVERTIR EN CODE |
| R-3 tableaux, pastilles, un bloc par club | garantie | `forme.py` plan, teamsoccer et derbymanager (deux clubs), test_forme | ARCHIVER |
| R-4 saisie complète, ordre de l'écran | garantie | `forme.py`, test_forme | ARCHIVER |
| R-5 aucun flou ; donnée absente = « fais l'export Y » | garantie en partie | `police.py` aveux, `fraicheur.py` Étape 0, test_fraicheur | ARCHIVER |
| R-6 court ; contradictions tranchées | décision | — | GARDER |
| R-7 ne jamais redemander ce qui est fait | garantie | `aujourdhui_sources` (registre `fait-*.md`), test_aujourdhui (cas `registre(...)`) | ARCHIVER |
| R-8 je tranche ; revirement déclaré | garantie en partie | `controle.py` d ; revirement : `garde.py` (lu par dossier) | ARCHIVER |
| R-9 vérifié avant d'être dit | garantie en partie | même ligne que I4 | CONVERTIR EN CODE |
| R-10 tactique = tableau complet + adversaires | garantie | `forme.py` formats tactique et adversaires, test_forme | ARCHIVER |
| R-11 consigne refusée seulement avec preuve | décision | = K7 | GARDER |
| R-12 Team Soccer : composition des deux clubs, « Passer » + cible | garantie | `forme.py` ts-compo, test_forme (« Passer ») | ARCHIVER |
| R-13 « que faire » = tour complet | garantie | `controle.py` l (catégories), test_controle ; `que_faire_blocs.py` (11 blocs) | ARCHIVER |
| A-1 série de défaites = changement fort | convertible | test `aujourdhui` : 2 défaites de ligue d'affilée → une ligne Composition ou Tactique 🟥/🟧 | CONVERTIR EN CODE |
| A-2 défaite = analyse chiffrée | garantie (lancement) | analyste lancé par `etat_jour` ; contenu : agent | ARCHIVER |
| A-3 argent : que fait-on de l'argent | garantie | `aujourdhui.ligne_capacite`, réserve `core.game_params` ; test_aujourdhui (« capacité ») | ARCHIVER |
| A-4 au moins un levier de transfert ou la raison | garantie | `etat_jour.texte_aucun_achat`, test_etat_jour | ARCHIVER |
| A-5 engagement : besoin d'abord | décision | — | GARDER |
| A-6 nouveauté = un test en amical | garantie (BasketVibe) | `docs/attentes/experiences-amicales-basketvibe.yaml` lu par `aujourdhui_sources`, test_experiences_deduites | ARCHIVER |
| A-7 conseils suivis C-nnn / L-nnn | garantie | `decision.py`, `evaluer_decisions.py`, `police.py` H3/H6, test_decision, test_evaluer, test_police | ARCHIVER |
| A-8 retard mesuré contre les autres clubs | convertible | vue gold de comparaison par jeu + test SQL | CONVERTIR EN CODE |
| A-9 chercher toutes les sources avant « absent » | = E6 | — | CONVERTIR EN CODE |
| A-10 initiative multi-jeux | obsolète | contraire à la simplification (une vue n'existe que si un code la lit) | ARCHIVER |
| A-11 changement de saison en 6 étapes | convertible | détection `season_id` nouveau dans une vue gold + bloc du plan, test | CONVERTIR EN CODE |
| A-12 amical quotidien composé seul ; transferts sur différences ; Finances « choix à faire » | garantie | `que_faire_blocs.py` (amical, Bloc Finances), test_que_faire_blocs, test_fraicheur | ARCHIVER |
| A-13 échéance de transfert < 2 h en tête | = N41 | test à écrire | CONVERTIR EN CODE |
| § 3 Domaines (tableau) | obsolète | description, aucune règle vérifiable | ARCHIVER |
| § 4 Enchaînement des agents | garantie en partie | `etat_jour.agents_a_lancer` + yaml `dependances` ; `decideur`/`synthese` obsolètes | ARCHIVER |
| § 5 Coût et session | décision | réglages de session | GARDER (une ligne) |

### 6.4 docs/regles-utilisateur.md

| Date · règle | Statut | Preuve ou test à écrire | Classe |
|---|---|---|---|
| 12-01 HN : changement de lineup = fiche publiée + lien | garantie | `forme.py` (lien `claude.ai/artifact/` ou brief tactique exigé), test_forme | ARCHIVER (la ligne reste dans l'historique git) |
| 11-30 achat qui entre dans le cinq → vente qui suit | convertible | aucune clé ; test `etat_jour` : achat motif (a) → ligne de vente nommée | CONVERTIR EN CODE |
| 11-30 commit direct sur main | décision | — | GARDER |
| 11-30 oublier Mes enchères dans la fraîcheur | garantie | `fraicheur.py`, test_fraicheur | ARCHIVER |
| 11-30 porte de fraîcheur, Étape 0, seuils | garantie | `fraicheur.py`, test_fraicheur | ARCHIVER |
| 11-30 fatigue « inconnue » si Roster périmé | garantie | test_fraicheur (« fatigue inconnue ») | ARCHIVER |
| 11-26 académie : signer pour le potentiel (High) | convertible | « à porter par l'agent académie, pas encore de clé » : test `etat_jour` « High testé → signer » | CONVERTIR EN CODE |
| 11-17 Marché + historique chaque jour, Personnel hebdo | garantie | `etat_jour.exports_periodiques` (yaml), test_etat_jour | ARCHIVER |
| 11-17 académie : très gros potentiel, taille, tout | garantie | clé `etat_jour.evenements.academie` + seuil du 18/11 | ARCHIVER |
| 11-17 preset adverse en ligue/coupe, pas en amical | garantie | clés `competitions.*` du yaml ; test_regles_utilisateur (clés) | ARCHIVER |
| 11-17 bonne offre / vente pour profit | garantie | clé `offres`, `etat_jour.motif_achat`, test_etat_jour | ARCHIVER |
| 11-17 personnel décidé par Claude | garantie | `personnel_propose`, `etat_jour.texte_personnel`, test_etat_jour, test_aujourdhui | ARCHIVER |
| 11-18 seuil académie décidé par Claude | garantie | `academie_signature`, test_aujourdhui | ARCHIVER |
| 11-19 police automatique ≥ 250 000, 3 par passage | garantie | `passage_quotidien.candidats_plan`, test_passage_quotidien | ARCHIVER |
| 11-19 Équipe 168 h ; Mes enchères si enchère ouverte | garantie | `etat_jour` (yaml), test_etat_jour | ARCHIVER |
| 11-19 contrôle « fait » seulement sur action de jeu | garantie (code) / convertible (test) | `controle.fait_declare` ; aucun test ne le nomme → cas dans test_controle | CONVERTIR EN CODE |
| 11-19 verdict police vaut 14 jours ; n ≥ 3 par poste ; gain ≥ 1,0 | garantie | `etat_jour` l. 771 + `aujourdhui_sources.lire_refus_police`, test_etat_jour (« verdict de plus de 14 jours oublié ») | ARCHIVER |
| 11-19 classements, onglets de ligue, N matchs à exporter | garantie | `etat_jour` (yaml `matchs_ligue`), `exports-a-faire/ligue-*.md`, test_etat_jour | ARCHIVER |
| 11-19 ajustement au poste (`bv_slot_fit`), fourchette min–max | convertible | « pas encore de clé » : test sur la ligne de vente (fourchette affichée) | CONVERTIR EN CODE |
| 11-18 mesure du lundi (rang ▲▼, force, trésorerie) | garantie | `aujourdhui.ligne_mesure`, test_aujourdhui (« Mesure de la semaine ») | ARCHIVER |
| 11-18 titulaires + remplaçants jeunes ; jamais remplaçant adulte | garantie | `etat_jour.motif_achat` (règle du 25/11 qui la précise), test_etat_jour (Szewczyk) | ARCHIVER |
| 11-18 prix « à 0 » = inconnu ; âge du Marché | garantie | clé `offres`, test_etat_jour / test_aujourdhui (« à 0 ») — à vérifier que le cas porte sur le prix | CONVERTIR EN CODE |
| 11-18 somme des plafonds > capacité → priorité | garantie | test_etat_jour (« ligne de priorité ») | ARCHIVER |
| 11-25 achat seulement (a) cinq, (b) jeune, (c) revente | garantie | `offres.motif_achat`, test_etat_jour | ARCHIVER |
| 11-25 fatigue fixée au coup d'envoi ; signal 22 | garantie | `etat_jour.controle_fatigue`, test_etat_jour (« signal (22, règle du 25/11) ») | ARCHIVER |
| 11-25 pas de relance académie sans rapport | garantie | `etat_jour` (`_tests_academie`) ; aucun test ne le nomme → cas à ajouter | CONVERTIR EN CODE |
| 11-25 police seulement pour les candidats filtrés ; 🟥 regroupées | garantie | `passage_quotidien.garde_fous`, test_passage_quotidien | ARCHIVER |
| 11-24 pas de fatigue en amical ; 🟥 seulement ligue/coupe | garantie | test_etat_jour (« amical … jamais 🟥 ») | ARCHIVER |
| 11-24 police sans « ** » ni majuscules | garantie | `etat_jour._refus_achat`, test_etat_jour | ARCHIVER |
| 11-24 « exporte la page du match sauvegardé avant le verrou » | garantie | `etat_jour.matchs.ligue`, test_aujourdhui (« heure limite du verrou ») | ARCHIVER |
| 11-17 traitement global, architecture solide | décision | principe de méthode | GARDER |
| 12-01 Marché périmé après 6 h | garantie | `fraicheur.MARCHE_MAX_H = 6`, `aujourdhui.MARCHE_FRAIS_H = 6`, test_aujourdhui (« Marché de 12 h ») | ARCHIVER |
| 12-02 réserve = 1 semaine de charges | garantie (base) / convertible (test) | `core.game_params.reserve_periodes` (`sql/core/040_reserve_1_semaine.sql`) ; test SQL de la valeur à ajouter | CONVERTIR EN CODE |
| 12-02 Marché > 6 h : aucune ligne d'achat/vente | garantie | `fraicheur.sans_transferts`, test_aujourdhui (« ni Acheter, ni Enchère … ») | ARCHIVER |
| 12-02 plafond ≤ médiane de la tranche | garantie | `etat_jour.enchere_max`, test_etat_jour (« médianes, 02/12 ») | ARCHIVER |
| 12-02 prospect signé = rapport consommé | garantie | `aujourdhui.academie`, test_aujourdhui (cas Bourdon) | ARCHIVER |
| 12-02 étude du Match Engine du lundi | garantie | `me_veille.py`, test_me_veille (« rien de neuf ») | ARCHIVER |

Bilan compté sur les tableaux 6.1 à 6.4 : 129 règles — classes : ARCHIVER 78, CONVERTIR EN CODE 31, GARDER 20 ; statuts : garantie (au moins en partie) 85, décision 22, convertible 14, obsolète 8.

## 7. Lot 1 (archivé le 02/12 par `git rm`, un commit par zone)

- `logo_club/` entier ;
- les modules de `pipelines/` classés ARCHIVER au § 3.1 et les tests classés ARCHIVER au § 3.2 ;
- les agents `decideur`, `retro`, `synthese`. **`veille` n'est pas archivé** : la correction 3 le classe GARDER (`outputs/<jeu>/veille/` est lu par `dossier.py`, l. 173 et 324).

Rien d'autre : aucun `drop` en base, aucune règle en prose retirée. Seule retouche de `CLAUDE.md`, imposée par `test_agents.py` (chaque agent cité doit exister) : `decideur`, `synthese`, `retro` retirés de la section Agents et de la règle 7. Il cite encore `recette.py`, archivé : à corriger avec les règles.

`fin_etape.py` avant et après le lot : un seul test rouge, le même, `test_bv_club_roster.py` 4/5 (donnée en base : 14 joueurs sans `team_id`), sans lien avec le lot.
