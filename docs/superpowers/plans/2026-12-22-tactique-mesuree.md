# Tactique mesurée — plan d'exécution (22/12/2026)

**But :** régler Tir, Rôle, zone et relais des marqueurs sur nos mesures, écrire une prévision par réglage et la juger après le match.
**Conception validée :** `docs/superpowers/specs/2026-12-22-tactique-mesuree-design.md` (utilisateur, 22/12 14:16 : « va y »).
**Exécution :** dans la session, un commit et un test par lot, dans l'ordre 1 et 3, 2, 4, 5.
**Gabarit que-faire :** bloc 3 (ligue ou coupe) : fiche ; bloc 4 (transferts) : vente ; bloc 6 (Match Engine) : bilan des prévisions ;
blocs 0, 1, 2, 5, 7, 8, 9, 10 : reportés, inchangés.

## Contraintes
- Ligue et coupe seulement ; la fiche d'amical ne change pas. Fonctions pures ; `lire_donnees` seule lecture de la base.
- Seuils dans `docs/attentes/jeux/basketvibe.yaml` (`fiche_ligue`), jamais dans le code.
- Données figées sans les nouvelles clés (`adresse`, `historique`) : anciennes règles de Tir et de Rôle.

## Lot 1 et 3 — `pipelines/reglages_ligue_basketvibe.py`
- `points_par_tir(j) -> tuple(a2, a3, total)` ; `tir(j, R)` ; `role(joueurs, cinq, quarts, off, R)` ; `bascules(Z)` lit `Z["seuils"]`.
- Tests : écart −0,16 → 1 ; 0,0 → 2 ; +0,11 → 3 ; 39 tirs à 3 → compétences, plafond 3 ; Rôle 5, 4, 3, 2, 1 ; zone 41 % et 9 %.

## Lot 2 — `pipelines/fiche_ligue_basketvibe.py`
- `etaler_marqueurs(cinq, donnees, cfg) -> (cinq, manques)` : échange au même poste entre deux quarts (somme de fit et minutes
  inchangées) jusqu'à deux des quatre meilleurs marqueurs par quart ; jamais un jeune de l'académie.
- `anticipation(...)` : adversaire qui neutralise → marqueur visé Off. focus 3 et Rôle 3, relais Off. focus 5 et Rôle 5.

## Lot 4 — `pipelines/previsions_basketvibe.py` (nouveau)
- `prevoir(donnees, cfg, reg, foc) -> list` : {sujet, mesure, attendu, bas, haut}, intervalle à 80 %.
- Critère machine de type `p` dans `conseils_basketvibe.py` ; jugé par le rapport d'après-match existant ; `bilan(conseils)` pour le plan.

## Lot 5 — Vente : `etat_jour.rotation(...)`, 10 places, sortant à vendre, jeune de 16 à 18 ans à talent ≥ 8 gardé.

## À surveiller
Joueur sans tir ; adversaire sans match en base ; un seul marqueur disponible ; joueur à 0 minute (prévision non testée) ;
effectif de 10 joueurs ou moins (aucune vente).
