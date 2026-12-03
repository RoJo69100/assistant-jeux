# Moteur unique : une chaîne de production pour tous les jeux (étude, 03/12/2026)

Lecture du code seulement : aucune requête, aucun code produit. Chaîne visée : **fixture → fiche → validateur → rapport →
conseils exécutables**, règles dans `docs/attentes/jeux/<jeu>.yaml`.

Méthode du classement : chaque fonction de premier niveau (lignes comptées par `ast`, décorateurs compris) et le reste du
module (lignes non vides : imports, constantes, requêtes) sont « propres au jeu » si leur texte cite le jeu (`bv_`,
`gold.bv_*`, `basketvibe`) ou une règle du jeu (postes, quarts, Intense, preset, focus, `fit_with_form`, amical/ligue…) ;
sinon « générique ». Classement lexical : c'est une **borne haute** du générique (ex. `controle_fatigue`, `motif_achat`,
`enchere_max` d'`etat_jour.py` passent « génériques » mais portent des règles BasketVibe).

## 1. BasketVibe : propre ou générique (lignes)

| fichier | lignes | propre | générique | part propre | blocs génériques principaux (≥ 8 lignes) |
|---|---|---|---|---|---|
| aujourdhui.py | 1 521 | 1 222 | 299 | 80 % | lire_tout, relire_echecs, ecrire_instantane, lire_sources, inconnu_si_perime, texte_avancement |
| etat_jour.py | 1 357 | 890 | 467 | 66 % | dans_horizon, controle_blessures, enchere_max, motif_achat (règles BV sans mot-clé) |
| que_faire_blocs.py | 899 | 519 | 380 | 58 % | classer, separer, controle_forme_fiche, plafonds_des_actions, demandes_traitees |
| passage_quotidien.py | 642 | 311 | 331 | 48 % | garde_fous, lancer_agent, valider_fiches, lancer_polices, annoter, statut_agents, vues_perimees |
| fiche_amical_basketvibe.py | 427 | 356 | 71 | 83 % | experiences_de |
| fiche_ligue_basketvibe.py | 494 | 452 | 42 | 91 % | fenetre_tirs, generer (squelette) |
| valider_fiche_basketvibe.py | 392 | 313 | 79 | 80 % | _tableau, lire_fiche, main |
| rapport_match_basketvibe.py | 309 | 251 | 58 | 81 % | facteurs (moyennes V/D) |
| rapport_entrainement_basketvibe.py | 354 | 216 | 138 | 61 % | niveau_mult, attendus, ecrire_conseils |
| conseils_basketvibe.py | 412 | 204 | 208 | 50 % | enregistrer, appliquer, clore_sans_verdict, ajouter, garantir_vue_fraiche |
| **total** | **6 807** | **4 734** | **2 073** | **70 %** | |

Lecture : les **générateurs** (fiches, validateur, rapports) sont propres au jeu à 80–91 % ; le générique est concentré dans
l'**orchestration** (`passage_quotidien` 52 %, `que_faire_blocs` 42 %) et dans le **cycle des conseils** (`conseils_basketvibe`
50 % : numérotation, enregistrement, statut, clôture). Aucune fonction ne lit le yaml d'un autre jeu : `basketvibe.yaml` est
lu sous son nom en dur.

## 2. Hockey Nation : la même chaîne, étape par étape

| étape | existe | où | manque | double un bloc BasketVibe |
|---|---|---|---|---|
| fixture | oui | `adapt.hockeynation_fixture` dans `core.fixture` ; mais le code lit `silver.hn_games` et les pages calendrier (`fiche_tactique.prochain`) | lecture par `core.fixture` | `fiche_*_basketvibe.lire_donnees` (fixture ±10 j) |
| fiche | oui | `fiche_tactique_hockeynation.py` (PRO, ISL, ISL21, HUA) + `fiche_html_hockeynation.py` | fiche FRM/U21/U17 (pick order, entraînement : bloc 5 du plan seulement) | `fiche_ligue` : composer sous contraintes, annexe des choix neutres |
| validateur | partiel | `fiche_tactique.controle()` (cases contre la saisie), `forme.py` (4 équipes) | contraintes de la fiche vérifiées hors du générateur | `valider_fiche_basketvibe` (lecture du tableau, contraintes) |
| rapport | partiel | `aujourdhui_hockeynation.juge_match` / `regles_du_match` (bloc 3, en ligne dans le plan) | rapport par match en fichier, figé et rejouable | `rapport_match` : résultat `my_result`, facteurs contre moyennes V/D |
| conseils exécutables | non | `TESTS` en dur (plan court 10 matchs, PP/PK 5 matchs) ; registre `match_engine_etat` | conseils C-nnn, critère machine, verdict | `conseils_basketvibe` (cycle complet) |
| règles dans le yaml | partiel | `seuils` (endurance des lignes) ; le reste en constantes Python (`PORTE_TACTIQUE_H`, `EXPORTS_UTILES`, `TESTS`) | portes de fraîcheur, tests | `fraicheur.py`, `etat_jour.exports_periodiques` |
| orchestration | oui | `aujourdhui_hockeynation.py` (5 blocs, 2 temps) | passage planifié | `aujourdhui.lire_tout` (≈ `lire_tout` HN en série), `lire_fait`/`deja` (≈ `lire_fait`/`fait_dit`), `bloc_exports` (≈ Étape 0) |

Hockey Nation : 1 934 lignes (plan, fiche, page HTML, registre, étude), 78 % propres au jeu par le même critère.

## 3. Interface proposée (la plus petite)

Un module générique par maillon, qui reçoit le **nom du jeu** et lit le yaml ; le jeu ne fournit que des **fonctions pures
nommées dans le yaml** (adaptateurs) et ses requêtes. Pas de classe ni de registre de plugins.

```yaml
# docs/attentes/jeux/<jeu>.yaml — trois clés nouvelles, lues par le code générique
fraicheur:            # porte d'avant fiche (remplace PORTE_TACTIQUE_H, EXPORTS_UTILES, fraicheur.py en dur)
  fiche: [{ export: Roster, max_h: 24 }, { export: Lineups, max_h: 24 }]
conseils:             # cycle commun ; seuls les types de critère sont propres au jeu
  fichier: outputs/<jeu>/conseils.yaml
  mesures: pipelines/<jeu>_mesures.py      # fonction mesurer(critere, donnees_du_match) -> valeur | None
fiche:
  generateur: pipelines/fiche_tactique_hockeynation.py
  contraintes: [{ type: distinct, par: unite }, { type: max, champ: minutes, seuil: 36 }]   # lues par le validateur
```

Fonctions génériques (déplacées, pas réécrites) : `conseils.enregistrer/appliquer/clore` (depuis `conseils_basketvibe`),
`fraicheur.porte(jeu, etape, ages)` et `lire_tout(executer, requetes)` (depuis `aujourdhui` et `passage_quotidien`),
`valider(tableau, contraintes)` (depuis `valider_fiche_basketvibe._tableau/lire_fiche` et `fiche_tactique.controle`).

## 4. Trois étapes ordonnées

**Étape 1 — Conseils exécutables pour Hockey Nation** (résultat visible : les deux tests ouverts deviennent C-nnn jugés).
- Faire : sortir de `conseils_basketvibe.py` le cycle (id, enregistrer, appliquer, clore, `vise`) vers `conseils.py` paramétré
  par `jeu` ; les types de critère a–g restent dans un module BasketVibe nommé par `conseils.mesures`. Hockey Nation : critère
  « réglage saisi » (lecture Lineups) et « marge de buts / xG » mesurés depuis les données de `juge_match`.
- Test d'acceptation : `outputs/hockeynation/conseils.yaml` contient le plan court (10 matchs) et PP/PK (5 matchs) avec critère
  machine ; rejouer 2 matchs PRO figés donne conforme/non conforme ; `test_conseils_basketvibe.py` et
  `test_rapport_match_basketvibe.py` passent sans changement de fixture.
- Doublon supprimé : `TESTS` et leur suivi dans `aujourdhui_hockeynation.py` ; le cycle n'existe qu'une fois.

**Étape 2 — Porte de fraîcheur et lecture communes** (résultat visible : l'Étape 0 de Hockey Nation a le même format que
celle de BasketVibe et ses seuils sont dans `hockeynation.yaml`).
- Faire : `fraicheur.porte(jeu, etape)` lit `fraicheur:` du yaml ; `lire_tout` parallèle unique (celui d'`aujourdhui.py`) ;
  registre « fait » unique (`aujourdhui.lire_fait/deja`).
- Test d'acceptation : fixtures HN (Roster de 30 h, Lineups de 2 h) → « Étape 0 : exporte Roster » et pas de fiche ; mêmes
  sorties que `bloc_exports`/`porte_tactique` actuels sur les fichiers `fait-*.md` existants ; tests de `fraicheur.py` inchangés.
- Doublons supprimés : `bloc_exports` (partie âges), `porte_tactique`, `lire_tout`, `lire_fait`, `fait_dit` de Hockey Nation.

**Étape 3 — Validateur et rapport de match communs** (résultat visible : la fiche PRO est rejetée sur une violation de
contrainte, et chaque match PRO joué a son rapport en fichier qui juge les conseils de l'étape 1).
- Faire : `valider(tableau, contraintes)` générique lu par les deux jeux ; squelette `rapport.generer(donnees, cfg)` :
  résultat par `my_result`, facteurs contre les moyennes V/D (depuis `rapport_match.facteurs`), jugement des conseils ; le
  contenu propre (quarts BasketVibe, xG/gardien Hockey Nation) reste dans des fonctions du jeu.
- Test d'acceptation : fiche PRO figée valide ; même fiche avec un joueur deux fois en PP → rejet nommé ; rapport HN figé
  identique au texte actuel du bloc 3 pour 2 matchs ; rejeu des 3 fixtures de rapport BasketVibe octet pour octet.
- Doublons supprimés : `fiche_tactique.controle`, `juge_match` en ligne dans le plan, `_tableau`/`lire_fiche` du validateur
  BasketVibe.

Non proposé : orchestrateur commun, passage planifié Hockey Nation, base de règles générique — aucun ne change ce que
l'utilisateur voit pour Hockey Nation à l'étape 1.

## 5. Avancement (03/12/2026)

- Étape 1 faite ; jugement corrigé : un seul verdict par conseil, sur sa fenêtre (`conseils.juger_fenetre`, `juger_echeances`).
- Étape 3 faite : `pipelines/validateur.py` (lecture des tableaux, contraintes sourcées `fiche.contraintes` des deux yaml),
  `pipelines/rapport.py` (squelette `generer`, `facteurs`), `pipelines/rapport_match_hockeynation.py` (un rapport par match PRO).
  Doublons supprimés : `fiche_tactique_hockeynation.controle` ; `juge_match`, `regles_du_match`, `moyennes` du plan ;
  `_tableau`, `lire_fiche`, `_cellules`, `_col`, `_entier` du validateur BasketVibe.
- Étape 2 (porte de fraîcheur commune) : faite le 03/12, voir ci-dessous.
- Correction du jugement par fenêtre (03/12) : « conforme » ou « non conforme » exige le réglage prouvé sur tous les matchs
  de la fenêtre, sinon « non testé : réglage prouvé sur N des M matchs » ; C-064 corrigé par `conseils.corriger` (trace dans
  la clé `correction` du conseil).

## Étape 2 : faite (03/12/2026)

Module commun `pipelines/fraicheur.py` : `porte(jeu, etape)` lit la clé `fraicheur` de `docs/attentes/jeux/<jeu>.yaml` ;
`perimes`, `exports_utiles`, `etape0_porte` servent Hockey Nation (Étape 0 au format Priorité | Catégorie | Action).
Lecture : `aujourdhui.lire_tout(executer, requetes=…)` est l'unique lecteur (parallèle) ; registre « fait » unique :
`aujourdhui.lire_fait(jour, base=…)` et `aujourdhui.deja(fait, cle, mots=…)` (un mot peut être un tuple : tous sur une ligne).

Seuils déplacés avec leur source :

| Jeu | Seuil | Valeur | Source |
|---|---|---|---|
| BasketVibe | Roster, fiche de ligue | < 24 h et après le dernier dimanche 04:00 | règle de l'utilisateur du 30/11 « Il doit s'arrêter à la liste d'exports » |
| BasketVibe | page du dernier match de ligue joué | en base | règle du 30/11 |
| BasketVibe | aperçu de l'adversaire | < 24 h | règle du 30/11 |
| BasketVibe | Roster, fiche d'amical | < 72 h | règle du 30/11 |
| BasketVibe | Marché | < 6 h | règles de l'utilisateur du 01/12 et du 02/12 |
| BasketVibe | Finances | < 24 h | règle du 30/11 (Mes enchères retirée le 30/11) |
| BasketVibe | Entraînement | après le dernier dimanche 04:00 | règle du 30/11 ; `entrainement.saisie` |
| BasketVibe | traitement de l'entraînement | dimanche 04:00 | règle du 30/11 |
| BasketVibe | durée d'un match (page demandée après) | 2 h | clé existante `etat_jour.duree_match_h` (relue, pas copiée) |

Sans source, copiés tels quels avec « repris du code le 03/12 » :

| Jeu | Seuil | Valeur |
|---|---|---|
| BasketVibe | fenêtre des matchs à jouer | aujourd'hui ou demain (1 jour) |
| Hockey Nation | Roster, saisie de la lineup PRO (`PORTE_TACTIQUE_H`) | ≤ 24 h (périmé au-delà) |
| Hockey Nation | Lineups PRO (`PORTE_TACTIQUE_H`) | ≤ 24 h (périmé au-delà) |
| Hockey Nation | exports utiles Roster et Scouting staff (`EXPORTS_UTILES`) | « à refaire » ; Scouting staff > 24 h |

News du club (exports utiles) : source « 03/12 : News demandées » (`docs/fiches/hockeynation/resume.md`).

Parité : sorties figées avant le déplacement (`pipelines/test_parite_moteur.py`, `pipelines/jeu_essai/parite/`) : plan
BasketVibe identique octet pour octet, `bloc_exports` sur les 14 registres `fait-*.md` × 7 cas et la porte PRO sur 7 cas
identiques. Acceptation : `pipelines/test_moteur_etape2.py` (Roster 30 h, Lineups 2 h → « ## Étape 0 : exporte Roster »,
aucune fiche) ; `test_fraicheur.py` inchangé et vert. Seul changement visible : l'Étape 0 de Hockey Nation prend le format
de BasketVibe.

Doublons supprimés de `aujourdhui_hockeynation.py` : `lire_tout`, `lire_fait`, `fait_dit`, `porte_tactique`,
`PORTE_TACTIQUE_H`, `EXPORTS_UTILES` et la partie âges de `bloc_exports` (pages de match et Training y restent).
