Amical contre Wrzos Zmigrod (05/12)
Verrou : sam. 05/12 07:45 (match 08:00, à domicile) — pas de preset, composition de TEST, sauvegarde du match ; à saisir aujourd'hui 05/12
Adversaire : Wrzos Zmigrod (aperçu du 04/12 11:28 : 17 joueurs) — test E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur tous les joueurs ; tout le reste au neutre
<!-- généré le 2026-12-04 23:48 Paris ; effectif capturé 04/12 09:02 ; aperçu adverse 04/12 11:28 -->
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Baron | Boyer | Bourdon | Legrand | Bernard |
| Q2 | Baron | Boyer | Leclerc | Legrand | Bernard |
| Q3 | Baron | Leclerc | Bourdon | Legrand | Bernard |
| Q4 | Boyer | Leclerc | Bourdon | Lefebvre | Fournier |
| Prol. | Baron | Leclerc | Bourdon | Legrand | Bernard |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | PG | PG | PG | — | PG | 36 | 3 | 3 | 3 | 3 |
| Boyer | PG | SG | SG | — | PG | — | 36 | 3 | 3 | 3 | 3 |
| Richard | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Bonnet | SG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Leclerc | SG | — | SF | SG | SG | SG | 36 | 3 | 3 | 3 | 3 |
| Bourdon | SF | SF | — | SF | SF | SF | 36 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Lefebvre | PF | — | — | — | PF | — | 12 | 3 | 3 | 3 | 3 |
| Legrand | PF | PF | PF | PF | — | PF | 36 | 3 | 3 | 3 | 3 |
| Bernard | C | C | C | C | — | C | 36 | 3 | 3 | 3 | 3 |
| Fournier | C | — | — | — | C | — | 12 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Brzeziński | PG | 3 | Perimeter (1) |
| Mazur | PG | 3 | Perimeter (1) |
| Michalak | PG | 3 | Perimeter (1) |
| Wachowicz | PG | 3 | Perimeter (1) |
| Ostapczuk | SG | 3 | Perimeter (1) |
| Petravičius | SG | 3 | Perimeter (1) |
| Garcia | SF | 3 | Perimeter (1) |
| Król | SF | 3 | Perimeter (1) |
| Malinowski | SF | 3 | Perimeter (1) |
| Przybylski | SF | 3 | Perimeter (1) |
| Asenov | PF | 3 | Perimeter (1) |
| Biernacki | PF | 3 | Perimeter (1) |
| Chojnacki | PF | 3 | Perimeter (1) |
| Krawczyk | PF | 3 | Perimeter (1) |
| Górski | C | 3 | Perimeter (1) |
| Nieto | C | 3 | Perimeter (1) |
| Pawłowski | C | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
- [ ] Min : Baron, Boyer, Leclerc, Bourdon, Legrand, Bernard 36 ; Lefebvre, Fournier 12 ; Richard, Bonnet, Gimenez 0
- [ ] Agress. = 3 pour les 11 ; Off. focus 3, Rôle 3, Tir 3 pour les 11
- [ ] Aucun joueur à plus de 36 min ; 5 joueurs différents par quart
- [ ] Adversaires : focus 3 et zone Perimeter (1) pour tous
## À exporter ensuite
La page du match amical Wrzos Zmigrod (05/12) après le match (~08:55), pour lire le test.
---
## Annexe — pourquoi

Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` (`fiche_amical`, `tactique`).

### Test (donné par le code)
test E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur tous les joueurs — `aujourdhui.test_en_cours` (file `docs/attentes/experiences-amicales-basketvibe.yaml` + registre `fait-*.md`, réglages joués `gold.bv_amical_reglage`). Seul ce réglage s'écarte du neutre.
Neutre de la config : Off. focus 3, Rôle 3, Tir 3, Agress. 3, focus 3, zone Perimeter ; ici : Agress. 3, focus 3, zone Perimeter (1).

### Composition (règles `fiche_amical`)
- Jeunes (21 ans ou moins) d'abord : Bourdon (16), Baron (17), Leclerc (17), Bernard (18), Boyer (20).
- Autres : Legrand (23).
- Titulaires de ligue ménagés (pris en dernier) : Richard (25), Bonnet (26), Gimenez (26), Fournier (28), Lefebvre (29) — ligue contre Naked Spartans le 05/12 20:00, moins de 24 h après l'amical.
- Titulaires de ligue (5 joueurs aux plus de minutes sur les 4 derniers matchs de ligue, `silver.bv_match_player_stats`) : Bonnet, Fournier, Lefebvre, Richard, Gimenez.
- 36 min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` ≥ 95 (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.
- Blessés exclus : aucun ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).

### Forme et fatigue (information)
- Baron : forme 5, fatigue 3,1 (relevé 04/12 09:02)
- Boyer : forme 6, fatigue 12,4 (relevé 04/12 09:02)
- Richard : forme 5, fatigue 21,4 (relevé 04/12 09:02)
- Bonnet : forme 8, fatigue 22,8 (relevé 04/12 09:02)
- Leclerc : forme 5, fatigue 2,7 (relevé 04/12 09:02)
- Bourdon : forme 6, fatigue 10,3 (relevé 04/12 09:02)
- Gimenez : forme 9, fatigue 18,6 (relevé 04/12 09:02)
- Lefebvre : forme 7, fatigue 21,6 (relevé 04/12 09:02)
- Legrand : forme 7, fatigue 15,4 (relevé 04/12 09:02)
- Bernard : forme 7, fatigue 18,6 (relevé 04/12 09:02)
- Fournier : forme 8, fatigue 21,4 (relevé 04/12 09:02)

### Adversaires
Aperçu exporté le 04/12 11:28 (`gold.bv_saisie_adversaires`) : 17 joueurs, dans l'ordre de l'écran ; focus 3 et zone Perimeter (1) pour tous.
Aucun achat, vente ni enchère.
