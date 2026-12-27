# Rapport d'entraînement BasketVibe — 27/12/2026 (semaine du 27/12)

Généré par `pipelines/rapport_entrainement_basketvibe.py` ; règles : `docs/attentes/jeux/basketvibe.yaml`, bloc `rapport_entrainement`. Relevé : `silver.bv_player_weekly` du 2026-12-27 ; gains : `gold.bv_training_gains_exact`, semaine 2026-12-27.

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
| PF | Lefebvre | Défense | Athlétisme | garder (age_30) |
| PF | Legrand | Rebond | Défense | garder (defaut) |
| C | Bernard | 2 points | Athlétisme | garder (defaut) |
| C | Fournier | Rebond | Défense | garder (defaut) |

**Limite de saisie : sauvegarder avant dim. 03/01 04:00 (Paris)** [fiche entrainement §2 (sauvegarder avant dimanche 04:00, Paris) [Obs]]. Rien à ressaisir : vérifie seulement l'écran.

## 2. Verdict par joueur

Attendu = base (principale 1,0, secondaire 0,5) × potentiel estimé au cycle précédent [skill basketvibe-entrainement 03 [M§8.3]] × facteur d'âge (`gold.bv_potential_estimate`) × niveau [skill basketvibe-entrainement 04 [M§8.4], interpolation : hypothèse]. Tolérance ± 0,15 [brief 2026-11-30-entrainement §5 (conseils C-145, C-146)].

| Joueur | Âge | Principale : avant → après (gain) | Attendu | Écart | Secondaire : avant → après (gain) | Attendu | Écart | Règle | Confiance |
|---|---|---|---|---|---|---|---|---|---|
| Baron | 18 | 3 points 47,40 → 49,00 (+1,600) | 1,600 | 0,000 | Défense 47,80 → 48,60 (+0,800) | 0,800 | 0,000 | defaut | élevée |
| Boyer | 21 | Passes 56,16 → 57,22 (+1,062) | 0,954 | 0,108 | Dribble 60,85 → 61,39 (+0,531) | 0,477 | 0,054 | defaut | élevée |
| Richard | 26 | Passes 71,14 → 71,88 (+0,744) | 0,715 | 0,029 | Défense 47,24 → 47,62 (+0,375) | 0,367 | 0,008 | defaut | élevée |
| Bonnet | 27 | Défense 47,74 → 48,31 (+0,574) | 0,555 | 0,019 | Dribble 36,65 → 36,94 (+0,287) | 0,277 | 0,010 | defaut | élevée |
| Leclerc | 18 | 3 points 53,60 → 55,20 (+1,600) | 1,600 | 0,000 | Défense 48,80 → 49,60 (+0,800) | 0,800 | 0,000 | defaut | élevée |
| Bourdon | 17 | Athlétisme 54,19 → 55,54 (+1,350) | 1,350 | 0,000 | 2 points 57,51 → 58,19 (+0,675) | 0,675 | 0,000 | defaut | élevée |
| Gimenez | 27 | 2 points 64,97 → 65,49 (+0,517) | 0,499 | 0,018 | 3 points 58,52 → 58,78 (+0,258) | 0,250 | 0,008 | defaut | élevée |
| Lefebvre | 30 | Défense 65,70 → 65,70 (0,000) | 0,000 | 0,000 | Athlétisme 63,37 → 63,37 (0,000) | 0,000 | 0,000 | age_30 | élevée |
| Legrand | 24 | Rebond 62,72 → 63,78 (+1,061) | 1,072 | −0,011 | Défense 52,36 → 52,89 (+0,530) | 0,536 | −0,006 | defaut | élevée |
| Bernard | 19 | 2 points 42,80 → 44,98 (+2,181) | 2,068 | 0,113 | Athlétisme 62,40 → 63,49 (+1,091) | 1,034 | 0,057 | defaut | élevée |
| Fournier | 29 | Rebond 64,70 → 64,89 (+0,196) | 0,192 | 0,004 | Défense 58,41 → 58,51 (+0,098) | 0,096 | 0,002 | defaut | élevée |

Règles (la première qui s'applique, dans l'ordre) : **age_30** 30 ans ou plus : l'entraînement n'apporte plus rien, saisie sans effet [skill basketvibe-entrainement 05 [M§8.5] ; fiche entrainement §2] ; **au_dela_80** compétence entraînée à 80 ou plus (×0,75 et moins) : changer [fiche entrainement §2 critère 1 [M§8.4]] ; **ecart_gain** gain mesuré hors tolérance : vérifier la sauvegarde du réglage ou une blessure, ne pas changer [fiche entrainement §2 critère 3] ; **entre_75_80** compétence entraînée entre 75 et 80 (×0,88) : garder, à surveiller [fiche entrainement §2 critère 1 [M§8.4]] ; **defaut** choix cohérent : ne pas changer pour rien (4 à 5 semaines pour juger) [fiche entrainement §2 critère 4 [Com 2026-09-01]].

Compétences entraînées à 70 ou plus : Richard Passes 71,9 (`silver.bv_player_weekly`).

## 3. Potentiel

Source : `gold.bv_potential_estimate` ; règle des 2 valeurs plausibles (âge interpolé, moins de 2 semaines concordantes) : fiche entrainement, Données (gold.bv_potential_estimate) et Livrable §1.

| Joueur | Âge | Potentiel | Confiance | Semaines concordantes / mesurées | Médiane `implied_mult` | Facteur d'âge |
|---|---|---|---|---|---|---|
| Baron | 18 | 8 | élevée | 11 / 11 | 1,600 | règle (manuel) |
| Bernard | 19 | 10 | moyenne (âge interpolé) | 11 / 11 | 2,200 | hypothèse (âge interpolé) |
| Bonnet | 27 | 7 ou 8 | faible (âge interpolé, 26–29 ans) | 1 / 11 | 1,531 | hypothèse (âge interpolé) |
| Bourdon | 17 | 6 | élevée | 5 / 5 | 1,350 | règle (manuel) |
| Boyer | 21 | 5 ou 6 | moyenne (âge interpolé) | 1 / 11 | 1,248 | hypothèse (âge interpolé) |
| Fournier | 29 | 8 | faible (âge interpolé, 26–29 ans) | 11 / 11 | 1,617 | hypothèse (âge interpolé) |
| Gimenez | 27 | 6 | faible (âge interpolé, 26–29 ans) | 11 / 11 | 1,378 | hypothèse (âge interpolé) |
| Leclerc | 18 | 8 | élevée | 11 / 11 | 1,600 | règle (manuel) |
| Lefebvre | 29 | 8 | faible (âge interpolé, 26–29 ans) | 10 / 10 | 1,633 | hypothèse (âge interpolé) |
| Legrand | 24 | 8 | moyenne (âge interpolé) | 10 / 11 | 1,653 | hypothèse (âge interpolé) |
| Richard | 26 | 8 | faible (âge interpolé, 26–29 ans) | 3 / 11 | 1,500 | hypothèse (âge interpolé) |

## 4. Conseils

- **C-212** (Entraînement du 27/12 : garder les 11 réglages ; gain mesuré au traitement du 27/12 = atte…) : **non conforme**
  - Bonnet defense semaine 2026-12-27 : |gain − 0,735| = 0,161 (attendu ≤ 0,15) : non
  - Lefebvre defense semaine 2026-12-27 : |gain − 0,192| = 0,192 (attendu ≤ 0,15) : non
  - Fournier rebounding semaine 2026-12-27 : |gain − 0,384| = 0,188 (attendu ≤ 0,15) : non
- Nouveau conseil (écrit dans `outputs/basketvibe/conseils.yaml`) : Entraînement du 03/01 : garder les 11 réglages ; gain mesuré au traitement du 03/01 = attendu ± 0,15 (rapport_entrainement_basketvibe.py) ; 20 critères machine (type g), jugés au traitement du 03/01.

## 5. Ce qui prouverait que j'ai tort

- Au relevé suivant, un gain hors de l'attendu ± 0,15 : réglage non sauvegardé, blessure ou potentiel mal estimé (jugé par ce script, conseil ci-dessus).
- Changement de saison (+1 an) avant le 03/01 : facteur d'âge différent, attendus faux pour tous.
