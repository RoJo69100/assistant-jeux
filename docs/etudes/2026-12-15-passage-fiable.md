# Passage fiable — 15/12/2026 (point D)

Question : pourquoi le passage de 10:40 a écrit `base-indisponible` 7 fois du 20/11 au 14/12 (27/11, 30/11, 05/12, 07/12, 10/12, 12/12, 14/12) ?
Sources : `cron.job_run_details` (connecteur Supabase, 15/12 08:35-08:45 Paris), journaux Postgres (`query_logs`), git, tâches planifiées du compte.
Rétention : `purge-cron` (job 3) efface les exécutions terminées depuis plus de 3 jours ; les exécutions coupées par un redémarrage (`end_time` vide) ne sont jamais effacées. Journaux Postgres : 14/12 disponible, 12/12 vide.

## D1 — Preuve, jour par jour

| Jour | Rafraîchissement en cours entre 10:25 et 10:55 (Paris) | Requêtes du passage expirées (8 s, rôle authenticator) | Collision |
|---|---|---|---|
| 14/12 | **oui** : job 1 lancé à 10:40:00 (30 pages Hockey Nation reçues à 10:26-10:27 ; 10:30 refusé par l'intervalle de 60 min, dernier lancement 09:30) ; état « server restarted », jamais terminé | **6** « canceling statement due to statement timeout » de 10:41:29 à 10:41:51, toutes via `sql_ro` : `gold.bv_captures_manquantes`, `gold.bv_finance_projection`, `gold.bv_etat_match` (critique : déclenche `echec_massif`), une requête d'aperçus de match, 2 au texte non journalisé. Le fichier dit « 6 requêtes sur 68 » | **prouvée**. Base interrompue ensuite (« last known up at 10:41:47 »), de retour à 11:58 ; causalité du plantage : **non prouvée** (aucun journal de mémoire) |
| 12/12 | **non** : jobs 1 de 10:00 à 11:20 tous refusés en 0,3-0,5 s ; aucune page des jeux des vues entre 10:00 et 10:55 ; premier rafraîchissement du jour à 12:30 | 3 sur 68 (fichier) ; noms inconnus : le fichier ne les liste pas et les journaux du 12/12 ne sont plus conservés | **non prouvée** (cause de la panne inconnue) |
| 13/12 (jour sans panne, témoin) | rafraîchissement 10:00-10:09 (544 s), fini avant le passage | aucune | — |
| 10/12 | étude du 11/12 : rafraîchissement lancé à 10:30, « server restarted » à 10:40:23 (ligne encore présente : `start_time` 10:40:24, `end_time` vide) | 15 sur 68 (fichier) ; noms non conservés | **probable** (rafraîchissement en cours jusqu'à 10:40:23, passage à 10:40-10:42 ; ordre exact non prouvé) |
| 27/11 | ligne encore présente : job 1 lancé à 10:40, « server restarted » | « 3 sondes sur 3 » TimeoutError (passage de 10:49) | **probable** |
| 30/11, 05/12, 07/12 | exécutions purgées | 30/11 : vues périmées de 66,6 h ; 05/12 : 8 sur 70 ; 07/12 : 4 sur 70 | non prouvée (plus de données) |

Conclusion : les créneaux bloqués de 034 couvraient 08:40 et 18:30 ; le passage réel tourne à 10:40 (tâche planifiée « BasketVibe passage quotidien », `40 9 * * *` UTC, seule tâche du compte). Rien n'empêchait un rafraîchissement de ≈ 9 min de démarrer à 10:30 ou 10:40, et 2 des 3 jours encore visibles en montrent un à 10:40 exactement.
Risque noté, non traité (horaires interdits) : la tâche est en UTC ; à l'heure d'été (28/03/2027) elle tournera à 11:40 Paris, hors du créneau 10:25-11:15 tiré de `passages.yaml`. Il faudra alors changer l'heure dans `passages.yaml` (et la migration qui en dérive) ou celle de la tâche.

## D2 — Source unique des passages

`docs/attentes/passages.yaml` : passage quotidien BasketVibe 10:40 **actif** ; 16:30, 08:40, 18:30 **inactifs** (aucune tâche planifiée à ces heures, aucun commit « Passage quotidien » récent à ces heures — dernier vers 16:30 le 27/11 15:58, 08:51 le 24/11, jamais vers 18:30) ; rapport d'académie du jeudi 09:00 et traitement du dimanche 04:00 : inactifs (événements du jeu, pas des sessions de l'assistant).
Créneau unique qui en dérive : **10:25-11:15**, dans `core.rafraichir_bloque` (042) et `passage_quotidien.CRENEAUX_BLOQUES` (relu par `creneaux_bloques()`). Contrôle : `cas_coherence` de `pipelines/test_sql_rafraichir.py` (rouge 18/48 avant, 48/48 après).

## D3 — Silence avant un rafraîchissement automatique

Décision pure : `core.rafraichir_bloque(p_maintenant, p_force, p_debut_a, p_derniere_page, p_plus_ancienne_page)` (surcharge du nom de 034 : l'accord ne nomme que les trois fonctions et le journal). Ordre : demande explicite → passe ; aucune page en attente → refus ; lancement depuis moins de 60 min → refus ; dernière page de moins de 20 min **et** plus ancienne de moins de 120 min → refus « pas avant HH:MM » ; sinon → passe.
Lecture des heures : `max/min(inserted_at)` des pages `id > last_page_id` des jeux des vues. EXPLAIN ANALYZE du 15/12 : `Index Scan using raw_pages_pkey`, 18 blocs, 1,6 ms.
Cas simulés (lecture seule, à lancer après application) :

```sql
select c, core.rafraichir_bloque(t, f, d, l, a) from (values
 ('force',            '2026-12-15 10:00+01'::timestamptz, true,  '2026-12-15 09:55+01'::timestamptz, '2026-12-15 09:59+01'::timestamptz, '2026-12-15 09:50+01'::timestamptz),
 ('aucune page',      '2026-12-15 10:00+01', false, '2026-12-15 08:00+01', null, null),
 ('page récente',     '2026-12-15 10:00+01', false, '2026-12-15 08:00+01', '2026-12-15 09:50+01', '2026-12-15 09:30+01'),
 ('intervalle 60',    '2026-12-15 10:00+01', false, '2026-12-15 09:30+01', '2026-12-15 09:00+01', '2026-12-15 08:55+01'),
 ('silence atteint',  '2026-12-15 10:00+01', false, '2026-12-15 08:00+01', '2026-12-15 09:40+01', '2026-12-15 09:00+01'),
 ('plafond atteint',  '2026-12-15 10:00+01', false, '2026-12-15 07:00+01', '2026-12-15 09:59+01', '2026-12-15 08:00+01')
) v(c, t, f, d, l, a);
```
Attendu : force → null ; aucune page → « aucune page nouvelle… » ; page récente → « page reçue à 09:50 … pas avant 10:10 » ; intervalle → « … pas avant 10:30 » ; silence atteint → null ; plafond atteint → null.
Le 14/12 avec cette règle : pages à 10:27, refus jusqu'à 10:47 — et de toute façon créneau 10:25-11:15.

## D4 — Vues fraîches avant le passage

`core.rafraichir_si_demande` (job 2, chaque minute) : de 10:10 à 10:15 (Paris, `at time zone 'Europe/Paris'`, jamais l'expression cron en UTC), si des pages des jeux des vues sont en attente et qu'aucune demande n'a été posée depuis 10:10, elle pose `demande_a` et lance `core.rafraichir_vues(true)`. Un rafraîchissement de 486 à 652 s lancé à 10:10 finit vers 10:18-10:21, avant le créneau ; une coupure à 15 min finirait à 10:25 et bloque 60 min (034).

## D5 — Journal

`core.rafraichi_journal (debut_a, vue, ms, declencheur 'auto'|'demande', clé (debut_a, vue))` : 9 lignes par rafraîchissement réussi (`core.page_meta` puis les 8 vues), lisible par `assistant_ro`, 30 jours (les lignes plus vieilles sont effacées au début de chaque rafraîchissement). **Un rafraîchissement qui échoue n'écrit rien** : `core.rafraichir_vues` est une seule transaction, la coupure ou le redémarrage annule aussi les lignes du journal ; les échecs restent visibles dans `cron.job_run_details` (3 jours).

## D6 — Durées

`DUREE_ALERTE_MIN` 10 → 13 (652 s, la plus longue réussite du 09/12 au 14/12, ne déclenche plus l'alerte 🟨). `rafraichir_avant_aujourdhui.py --max-s` : 330 → 540 s par défaut (540 + 20 + 30 ≤ 600 s d'un appel d'outil). Skills `sixzeroleague-aujourdhui` et `teamsoccer-aujourdhui` : réponse autre que « à jour » → relancer la même commande une fois. Aucun rafraîchissement réel lancé pour tester.

## Application

Migration `sql/core/042_rafraichir_passages.sql` : l'appel du connecteur (08:47) a expiré sans accord ; l'utilisateur l'a collée dans l'éditeur SQL de Supabase avant 09:06 (heure exacte non donnée). Relu sur la base le 15/12 à 09:06-09:08 (Paris) :

| Contrôle | Résultat |
|---|---|
| Objets de 042 présents | `core.rafraichi_journal` existe ; 2 fonctions `core.rafraichir_bloque` ; créneau 10:25 dans la version à 1 argument ; 10:10 dans `core.rafraichir_si_demande` ; journal écrit par `core.rafraichir_vues` |
| Jobs 1 et 2 | actifs, inchangés : 1 `*/10 * * * *` `set statement_timeout = '15min'; select * from core.rafraichir_vues(false)` ; 2 `* * * * *` `set statement_timeout = '15min'; select core.rafraichir_si_demande()` |
| Pages en attente avant l'appel | 0 (décision pure : « aucune page nouvelle des jeux des vues ») |
| `core.rafraichir_vues(false)` (coupure de sécurité à 5 s) | « (aucune page nouvelle) », 0 ms : aucun calcul |
| Créneaux (`core.rafraichir_bloque(t)`, 15/12) | 10:24 null · 10:25 bloqué · 10:40 bloqué · 11:14 bloqué · 11:15 null · 08:40 null · 18:30 null |

Les 6 cas simulés (lecture seule) :

| Cas | Résultat | Attendu |
|---|---|---|
| force | null (passe) | oui |
| aucune page | « aucune page nouvelle des jeux des vues » | oui |
| page récente | « page reçue à 09:50, 20 min de silence attendues (plus ancienne page en attente : 09:30, plafond 120 min) : pas avant 10:10 » | oui |
| intervalle 60 | « dernier rafraîchissement lancé à 09:30, automatique au plus une fois par heure : pas avant 10:30 » | oui |
| silence atteint | null (passe) | oui |
| plafond atteint | null (passe) | oui |

Heure d'été : `passages.yaml` porte `heure_ete.decision` (vide) ; à partir du 14/03/2027, `test_sql_rafraichir.py` échoue tant qu'elle ne vaut pas `decaler-tache` ou `changer-heure`.
Non vérifié en réel : la demande de 10:10 (aucune page en attente à 09:06 ; elle ne partira que si des pages arrivent avant 10:10) et le premier journal (au prochain rafraîchissement réussi).


---
28/12/2026 (consigne de l utilisateur) : le passage passe de 10:40 à 00:01 (liste des exports seule, plan à « fait »), migration sql/core/050_passage_00h01.sql. Les heures ci-dessus sont celles du passage de 10:40 (15/12 au 28/12) ; elles deviennent : créneau bloqué 23:46-00:36, plage de demande d un passage 23:56-00:26, demande avant passage de 23:31 à 23:36 (toutes coupées à minuit en SQL).
