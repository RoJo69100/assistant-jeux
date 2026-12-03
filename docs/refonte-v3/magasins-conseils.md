# Conseils BasketVibe : trois magasins pour un même objet (inventaire du 03/12/2026, étape 1d-i ter)

Chiffres lus le 03/12/2026 vers 10:10 (Paris) : fichiers du dépôt et `python -I pipelines/sql.py`.

## Inventaire

| Magasin | Qui écrit | Qui lit | Lignes (BasketVibe) | Dernier ajout |
|---|---|---|---|---|
| `outputs/basketvibe/learnings.md` | agents match, tactique, transferts, entraînement, académie (à la main) ; `export_learnings_md.py` (régénération depuis learn.*) | `dossier.py` (git diff du delta, recherche de mots), `police.py` (H6 : statut des L-nnn, via `migrer_learnings.lire_jeu`), `aujourdhui_sources.lire_conseils` (L4 : conseils dont la date du critère tombe aujourd'hui ou demain), `migrer_learnings.py`, `aujourdhui_hockeynation.py` (HN seulement), agent tactique (lecture) | 43 L-nnn, 189 C-nnn, 56 lignes de journal | conseil C-185/C-186 du 02/12 ; L-nnn et journal du 30/11 |
| learn.decision | `decision.py` (journal de décisions, refonte v2), `migrer_learnings.py` (import du 02/11) | `evaluer_decisions.py` (via gold.decisions_a_evaluer), `revue_hebdo.py`, `relier_faits.py`, `aujourdhui.py` (décisions d'achat ouvertes, décisions « proposed »), `export_learnings_md.lire_base` (→ `dossier.py`, `garde.py`) | 157 (138 migrées, 19 créées en base) | 13/11/2026 (« n'est plus alimentée depuis le 13/11 », `aujourdhui_sources.py`) |
| learn.outcome | `evaluer_decisions.py` | `revue_hebdo.py`, `export_learnings_md.lire_base` | 28 | 16/11/2026 |
| learn.lesson | `migrer_learnings.py`, `evaluer_decisions.py` (n_for, n_against, statut) | `police.py` (statut d'une L-nnn citée, via le fichier exporté), `revue_hebdo.py`, `decision.py` | 37 | 02/11/2026 |
| `outputs/basketvibe/conseils.yaml` | `fiche_amical_basketvibe.py`, `fiche_ligue_basketvibe.py` (conseils et critères machine), `rapport_match_basketvibe.py` (verdicts), `conseils_basketvibe.py` (reprise, clôture) | `rapport_match_basketvibe.py`, agent match (statuts) | 129 : 26 ouverts, 97 clos sans verdict, 2 conformes, 3 non conformes, 1 non testé | 02/12/2026 (reprise) |

Constat : les trois magasins divergent depuis la migration du 02/11. 51 C-nnn ont été écrits dans learnings.md sans passer par learn.decision (189 lignes contre 138 migrées) ; learn.decision et learn.outcome ne bougent plus depuis le 13/11 et le 16/11.

## Cause de l'échec de `export_learnings_md --check` (C-185 absent de la base)
`exporter()` apparie chaque ligne C-nnn du fichier, dans l'ordre, à la décision migrée de même rang (`origine.ordre`). Les C-nnn ajoutés à la main dans learnings.md après la migration du 02/11 n'ont pas de rang en base. Les lignes 0 à 137 s'apparient, puis les suivantes, de C-185 jusqu'à la fin du fichier, sont signalées absentes. Le contrôle était donc voué à l'échec dès qu'un agent écrivait dans le fichier au lieu de la base.
Ce qui en dépendait : rien. Aucun hook, aucun test et aucune routine n'appelle `--check`, et `evaluer_decisions.py` ne lit pas learnings.md. `dossier.py` et `garde.py` n'utilisent que `lire_base`, et `test_migrer.py` que `exporter`.
Fait le 03/12 : `--check` est retiré et BasketVibe est exclu de l'export (gelé).

## Cible proposée (non exécutée, sauf le gel)
1. **Paris = `conseils.yaml` seul** : écrits par le code (fiches), jugés par le code (rapport). Un agent qui conseille un achat, un entraînement ou l'académie passe par une fonction de `conseils_basketvibe.py` avec un critère machine, et n'écrit plus dans learnings.md (consignes des agents tactique, transferts, entraînement et académie à modifier).
2. **learnings.md gelé** (fait le 03/12 : en-tête et `pipelines/test_learnings_gele.py`) : historique lu par `dossier.py`, par `police.py` pour les L-nnn et par `migrer_learnings.py`. Le bloc L4 du plan (`aujourdhui_sources.lire_conseils`) n'y trouvera plus d'échéance : à rebrancher sur `conseils.yaml` (conseils ouverts dont le match visé est aujourd'hui ou demain).
3. **Tables learn.*** :
   - learn.decision et learn.outcome : en lecture seule pour BasketVibe (historique de l'évaluation v2, 28 verdicts). `evaluer_decisions.py`, `relier_faits.py` et la ligne d'évaluation d'`aujourdhui.py` (l. 1196) sont à retirer du plan BasketVibe une fois L4 rebranché ; `revue_hebdo.py` est à rebrancher sur les verdicts de `conseils.yaml`.
   - learn.lesson : à garder comme seul magasin des enseignements L-nnn (statut, pour et contre), à alimenter depuis les verdicts de `conseils.yaml` (un levier non conforme deux fois = leçon contredite). Sinon, figer aussi et faire lire `police.py` dans learnings.md seulement, comme aujourd'hui.
   - Autres jeux : inchangé, leurs learnings.md et learn.* restent actifs.
