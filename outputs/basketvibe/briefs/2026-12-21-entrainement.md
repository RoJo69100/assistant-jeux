# Rapport d'entraînement BasketVibe — 21/12/2026 (semaine du 20/12)

Généré par `pipelines/rapport_entrainement_basketvibe.py` ; règles : `docs/attentes/jeux/basketvibe.yaml`, bloc `rapport_entrainement`. Relevé : `silver.bv_player_weekly` du 2026-12-20 ; gains : `gold.bv_training_gains_exact`, semaine 2026-12-20.

## 1. Fiche de saisie (aujourd'hui, ordre de l'écran) : aucun changement

| Poste | Joueur | Principale | Secondaire | Décision |
|---|---|---|---|---|
| PG | Baron | 3 points | Défense | garder (defaut) |
| PG | Boyer | Passes | Dribble | garder (defaut) |
| PG | Richard | Passes | Défense | garder (defaut) |
| SG | Bonnet | Défense | Dribble | garder (defaut) |
| SG | Leclerc | 3 points | Défense | garder (defaut) |
| SF | Bourdon | Athlétisme | 2 points | garder (defaut) |
| SF | Gimenez | 2 points | 3 points | garder (defaut) |
| PF | Lefebvre | Défense | Athlétisme | garder (defaut) |
| PF | Legrand | Rebond | Défense | garder (ecart_gain) |
| C | Bernard | 2 points | Athlétisme | garder (defaut) |
| C | Fournier | Rebond | Défense | garder (defaut) |

**Limite de saisie : sauvegarder avant dim. 27/12 04:00 (Paris)** [fiche entrainement §2 (sauvegarder avant dimanche 04:00, Paris) [Obs]]. Rien à ressaisir : vérifie seulement l'écran.

## 2. Verdict par joueur

Attendu = base (principale 1,0, secondaire 0,5) × potentiel estimé au cycle précédent [skill basketvibe-entrainement 03 [M§8.3]] × facteur d'âge (`gold.bv_potential_estimate`) × niveau [skill basketvibe-entrainement 04 [M§8.4], interpolation : hypothèse]. Tolérance ± 0,15 [brief 2026-11-30-entrainement §5 (conseils C-145, C-146)].

| Joueur | Âge | Principale : avant → après (gain) | Attendu | Écart | Secondaire : avant → après (gain) | Attendu | Écart | Règle | Confiance |
|---|---|---|---|---|---|---|---|---|---|
| Baron | 17 | 3 points 45,80 → 47,40 (+1,600) | 1,600 | 0,000 | Défense 47,00 → 47,80 (+0,800) | 0,800 | 0,000 | defaut | élevée |
| Boyer | 20 | Passes 55,05 → 56,16 (+1,111) | 1,023 | 0,088 | Dribble 60,30 → 60,85 (+0,555) | 0,512 | 0,043 | defaut | élevée |
| Richard | 25 | Passes 70,23 → 71,14 (+0,913) | 0,908 | 0,005 | Défense 46,79 → 47,24 (+0,457) | 0,457 | 0,000 | defaut | élevée |
| Bonnet | 26 | Défense 46,99 → 47,74 (+0,750) | 0,735 | 0,015 | Dribble 36,28 → 36,65 (+0,375) | 0,367 | 0,008 | defaut | élevée |
| Leclerc | 17 | 3 points 52,00 → 53,60 (+1,600) | 1,600 | 0,000 | Défense 48,00 → 48,80 (+0,800) | 0,800 | 0,000 | defaut | élevée |
| Bourdon | 16 | Athlétisme 52,84 → 54,19 (+1,350) | 1,350 | 0,000 | 2 points 56,84 → 57,51 (+0,675) | 0,675 | 0,000 | defaut | élevée |
| Gimenez | 26 | 2 points 64,30 → 64,97 (+0,675) | 0,661 | 0,014 | 3 points 58,18 → 58,52 (+0,338) | 0,331 | 0,007 | defaut | élevée |
| Lefebvre | 29 | Défense 65,51 → 65,70 (+0,196) | 0,192 | 0,004 | Athlétisme 63,27 → 63,37 (+0,098) | 0,096 | 0,002 | defaut | élevée |
| Legrand | 23 | Rebond 61,53 → 62,72 (+1,190) | 0,324 | 0,866 | Défense 51,77 → 52,36 (+0,595) | 0,162 | 0,433 | ecart_gain | moyenne |
| Bernard | 18 | 2 points 40,60 → 42,80 (+2,200) | 2,200 | 0,000 | Athlétisme 61,30 → 62,40 (+1,100) | 1,100 | 0,000 | defaut | élevée |
| Fournier | 28 | Rebond 64,31 → 64,70 (+0,388) | 0,384 | 0,004 | Défense 58,22 → 58,41 (+0,194) | 0,192 | 0,002 | defaut | élevée |

Règles (la première qui s'applique, dans l'ordre) : **age_30** 30 ans ou plus : l'entraînement n'apporte plus rien, saisie sans effet [skill basketvibe-entrainement 05 [M§8.5] ; fiche entrainement §2] ; **au_dela_80** compétence entraînée à 80 ou plus (×0,75 et moins) : changer [fiche entrainement §2 critère 1 [M§8.4]] ; **ecart_gain** gain mesuré hors tolérance : vérifier la sauvegarde du réglage ou une blessure, ne pas changer [fiche entrainement §2 critère 3] ; **entre_75_80** compétence entraînée entre 75 et 80 (×0,88) : garder, à surveiller [fiche entrainement §2 critère 1 [M§8.4]] ; **defaut** choix cohérent : ne pas changer pour rien (4 à 5 semaines pour juger) [fiche entrainement §2 critère 4 [Com 2026-09-01]].

Compétences entraînées à 70 ou plus : Richard Passes 71,1 (`silver.bv_player_weekly`).

## 3. Potentiel

Source : `gold.bv_potential_estimate` ; règle des 2 valeurs plausibles (âge interpolé, moins de 2 semaines concordantes) : fiche entrainement, Données (gold.bv_potential_estimate) et Livrable §1.

| Joueur | Âge | Potentiel | Confiance | Semaines concordantes / mesurées | Médiane `implied_mult` | Facteur d'âge |
|---|---|---|---|---|---|---|
| Baron | 17 | 8 | élevée | 10 / 10 | 1,600 | règle (manuel) |
| Bernard | 18 | 10 | élevée | 10 / 10 | 2,200 | règle (manuel) |
| Bonnet | 26 | 7 | faible (âge interpolé, 26–29 ans) | 10 / 10 | 1,531 | hypothèse (âge interpolé) |
| Bourdon | 16 | 6 | élevée | 4 / 4 | 1,350 | règle (manuel) |
| Boyer | 20 | 5 | moyenne (âge interpolé) | 10 / 10 | 1,248 | hypothèse (âge interpolé) |
| Fournier | 28 | 8 | faible (âge interpolé, 26–29 ans) | 10 / 10 | 1,617 | hypothèse (âge interpolé) |
| Gimenez | 26 | 6 | faible (âge interpolé, 26–29 ans) | 10 / 10 | 1,378 | hypothèse (âge interpolé) |
| Leclerc | 17 | 8 | élevée | 10 / 10 | 1,600 | règle (manuel) |
| Lefebvre | 29 | 8 | faible (âge interpolé, 26–29 ans) | 10 / 10 | 1,633 | hypothèse (âge interpolé) |
| Legrand | 23 | 8 | moyenne (âge interpolé) | 9 / 10 | 1,653 | hypothèse (âge interpolé) |
| Richard | 25 | 7 | élevée | 8 / 10 | 1,500 | règle (manuel) |

## 4. Conseils

- **C-203** (Entraînement du 20/12 : garder les 11 réglages ; gain mesuré au traitement du 20/12 = atte…) : **non conforme**
  - Legrand rebounding semaine 2026-12-20 : |gain − 0,324| = 0,866 (attendu ≤ 0,15) : non
  - Legrand defense semaine 2026-12-20 : |gain − 0,162| = 0,433 (attendu ≤ 0,15) : non
- Nouveau conseil (écrit dans `outputs/basketvibe/conseils.yaml`) : Entraînement du 27/12 : garder les 11 réglages ; gain mesuré au traitement du 27/12 = attendu ± 0,15 (rapport_entrainement_basketvibe.py) ; 22 critères machine (type g), jugés au traitement du 27/12.

## 5. Ce qui prouverait que j'ai tort

- Au relevé suivant, un gain hors de l'attendu ± 0,15 : réglage non sauvegardé, blessure ou potentiel mal estimé (jugé par ce script, conseil ci-dessus).
- Changement de saison (+1 an) avant le 27/12 : facteur d'âge différent, attendus faux pour tous.
