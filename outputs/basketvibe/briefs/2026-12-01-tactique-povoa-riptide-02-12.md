Ligue contre Póvoa Riptide (02/12)
Verrou : mer. 02/12 19:45 (match 20:00) — preset de l'adversaire (voir ses joueurs), puis saisie et SAUVEGARDE du match
Adversaire : Póvoa Riptide (11 joueurs, Preview du 30/11 21:21 ; 3 rencontres : 16/09 L −29, 12/10 L −3, 07/11 L −24)
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Richard | Bonnet | Legrand | Fournier | Lefebvre |
| Q2 | Bonnet | Bourdon | Legrand | Lefebvre | Bernard |
| Q3 | Richard | Bourdon | Gimenez | Fournier | Bernard |
| Q4 | Richard | Bonnet | Legrand | Fournier | Lefebvre |
| Prol. | Richard | Bonnet | Legrand | Fournier | Lefebvre |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baron | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
| Boyer | PG | — | — | — | — | — | 0 | 3 | 3 | 2 | 3 |
| Richard | PG | PG | — | PG | PG | PG | 36 | 2 | 1 | 2 | 3 |
| Bonnet | SG | SG | PG | — | SG | SG | 36 | 4 | 5 | 5 | 3 |
| Leclerc | SG | — | — | — | — | — | 0 | 3 | 3 | 2 | 3 |
| Bourdon | SF | — | SG | SG | — | — | 24 | 3 | 3 | 3 | 3 |
| Gimenez | SF | — | — | SF | — | — | 12 | 4 | 3 | 3 | 3 |
| Lefebvre | PF | C | PF | — | C | C | 36 | 4 | 4 | 1 | 3 |
| Legrand | PF | SF | SF | — | SF | SF | 36 | 3 | 3 | 1 | 3 |
| Bernard | C | — | C | C | — | — | 24 | 3 | 3 | 1 | 3 |
| Fournier | C | PF | — | PF | PF | PF | 36 | 2 | 2 | 1 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Freitas | PG | 2 | Perimeter (1) |
| Mendes | PG | 3 | Perimeter (1) |
| Monteiro | SG | 4 | Perimeter (1) |
| Castro | SF | 3 | Perimeter (1) |
| Fonseca | SF | 3 | Perimeter (1) |
| Bucci | PF | 3 | Rim (5) |
| Moura | PF | 3 | Rim (5) |
| Ramos | PF | 3 | Rim (5) |
| Almeida | C | 3 | Rim (5) |
| Henriques | C | 3 | Rim (5) |
| Machado | C | 3 | Rim (5) |
## Après sauvegarde, vérifie
- [ ] Ré-ouvre J14 : 11 joueurs ; Min Richard, Bonnet, Legrand, Lefebvre, Fournier 36 ; Bourdon, Bernard 24 ; Gimenez 12 ; Baron, Leclerc, Boyer 0
- [ ] Q1, Q4 et Prol. : Legrand au SF (Gimenez absent) ; Q3 : Richard, Bourdon, Gimenez, Fournier, Bernard
- [ ] Agress. 3 pour les 11 ; Bonnet Off. focus 4, Rôle 5, Tir 5 ; Gimenez Off. focus 4 ; Tir 1 pour Lefebvre, Legrand, Fournier, Bernard
- [ ] Focus 4 sur Monteiro seul, 2 sur Freitas seul, 3 sur les 9 autres ; les 11 lignes affichées, zone Middle remplacée
## À exporter ensuite
La page du match J14 sauvegardé (avant 19:45), puis le Report après le match.
---
## Annexe — pourquoi
Ligue, moteur v4, fiche corrigée le 01/12 (10:42 Paris) à partir de celle du 30/11. Les 3 tableaux dépassent 40 lignes avant `---` : incompressible. Aucun achat, vente ni enchère.

### Corrections appliquées
1. **Demande : Gimenez sort du cinq.** Gimenez, fatigue relevée 29,15 (30/11), estimée 22,7 au 02/12 20:00 (règle du 25/11 : −(0,5 + 10 %) par nuit, 2 nuits ; `gold.bv_roster_now`), la plus haute de l'effectif. La pénalité est fixée au coup d'envoi : baisser ses minutes ne la change pas, donc il quitte Q1, Q4 et Prol. Remplaçant reposé : **Legrand** (fatigue 13,77 → 10,2 estimée, forme 7), SF `fit_with_form` 50,8 contre 67,2 pour Gimenez (−16,4 au poste ; `gold.bv_slot_fit`). Bourdon (6,5, SF 52,2) est plus frais mais junior de 16 ans : déjà 24 min, 36 + 12 hors plafond de minutes ; non retenu pour le cinq.
2. **Analyste du 24/11 (J10 Wrzos), chaque correction :** (a) Lefebvre ≤ 36 min : 36 min, jamais 48 (`over_36`, −20 % [M§5.7]) ✔ ; (b) Q3 avec un tireur à 3 pts : Gimenez (Tir 3) gardé en Q3 seulement, 12 min, c'est l'unique quart où il joue (conflit possible avec la demande : si la pénalité de fatigue s'applique dès qu'il joue, Bourdon SF Q3 (52,2) le remplace, au prix du tir à 3 pts) ✔ ; (c) aucun Light sur un joueur à plus de 6 % des tirs, Intense × 1 ✔ (Light seulement Freitas, 4,8 %) ; (d) un rebondeur de plus en Q3 : Bernard au C en Q3 (et Q2) ✔ ; (e) lancers de fin de match : Bonnet et Lefebvre sur le terrain en Prol. ✔ ; Albano (en vente) absent de l'effectif (`gold.bv_roster_now`, 11 joueurs) ✔ ; Boyer rôle 3 / tir 2 : valeur de la fiche.
3. Reste du plan inchangé (réglage qui marche, J12 W +16) : consignes, focus, zones du 30/11.

### Contrôle SQL (plan en `values` joint à `gold.bv_slot_fit`, 01/12)
- 20 emplacements Q1 à Q4 : 5/5 trouvés par quart, 5 joueurs différents ; Prol. 5/5 ; `height_eff` min 99,2 (≥ 95) ; `fit_with_form` moyen Q1 57,1, Q2 55,3, Q3 56,9, Q4 57,1, Prol. 57,1 (Q1/Q4 : 60,4 avec Gimenez, −3,3) ; aucun `injury_return_on`.
- Minutes : 36 / 36 / 36 / 36 / 36 (Richard, Bonnet, Lefebvre, Legrand, Fournier) + 24 + 24 + 12 = 240 ; aucun au-delà de 36 en temps réglementaire.
- Fatigue estimée au 02/12 20:00 : Gimenez 22,7 ; Bonnet 21,2 ; Lefebvre 20,5 ; Fournier 20,2 ; Richard 19,9 ; Bernard 15,0 ; Boyer 11,5 ; Legrand 10,2 ; Bourdon 6,5 ; Baron et Leclerc < 3. Relevé de fatigue encore celui du 30/11 (rien de plus récent en base).
- Juniors : Bourdon et Bernard 24 min chacun, 2 par quart en Q2 et Q3, 0 en Q1/Q4 (≤ 2) : 4 800 chacun, 9 600 [M§10.1.3]. Coût PS Bourdon ≈ 0 au SG (53,2 contre Boyer 48,6), Bernard −0,9 au C. Baron et Leclerc à 0 : −4,4 PS pour +2 400 par 12 min, non pris.

### Données adverses (30/11, inchangées)
- `gold.bv_saisie_adversaires` : 11 joueurs ; Machado (C) nouveau, inconnu : focus neutre, export à faire. Focus et tactique adverses : inconnus, aucun effet déduit.
- 07/11 (`gold.bv_match_opp_focus`) : Monteiro SG 21,4 % (21 pts, 11 tirs à 3 pts), Castro SF 19,0 % (22 pts, Light), Fonseca 10,7 %, Bucci 9,5 %, Moura 9,5 %, Almeida 9,5 %, Henriques 7,1 %, Mendes 4,8 %, Freitas 4,8 %, Ramos 3,6 %. 12/10 : Almeida 20,7 %, Castro 14,9 % (23 pts en Light), Fonseca 14,9 %. Rotation changeante : confiance faible.

### Focus défensif
Intense (4) Monteiro seul (L-033, un seul Intense) ; Castro Normal (jamais Light, L-043) ; Light (2) Freitas seul (4,8 %) ; les 8 autres Normal, Machado neutre ; Perimeter PG/SG/SF, Rim PF/C, Middle évitée (L-027). Faux si Monteiro ou Castro > 25 pts.

### Blessés et plan B
Aucun blessé. Plan B (`fit_with_form`) : SF Legrand → Bourdon (52,2) ; SG Bonnet → Gimenez (67,5) ; C Lefebvre → Fournier (56,5) ; PG Richard → Boyer (49,5). Si le relevé du 02/12 montre Legrand > 20 ou un blessé : Bourdon au SF.

Anticipation (hypothèse) : Póvoa met peut-être un focus fort sur Bonnet (Tir 5) ; si l'export montre Bonnet sous 40 % de tirs réussis, Lefebvre et Gimenez (Q3) portent le tir. Aucune donnée sur leurs focus : confiance faible. Sans Gimenez en Q1/Q4, notre tir à 3 pts dépend de Bonnet seul : critère faux si 3P% de l'équipe < 25 % sur Q1+Q4 (`silver.bv_match_events`).

### Évolution
C-177, C-178 et C-180 gardés ; aucun nouveau conseil ajouté (changement de poste dicté par la fatigue, pas un nouveau levier). Levier « Light sur joueur à plus de 6 % » : interdit.
