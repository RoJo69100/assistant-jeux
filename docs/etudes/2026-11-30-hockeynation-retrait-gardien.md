# Hockey Nation — retrait du gardien en fin de match (30/11/2026, 23 h)

**Corrigé le 30/11 à 23 h 15 : le verdict « jamais à 2 buts » est retiré.** Le § 2 coupait à 120 s de la fin alors que les retraits à 2 buts
ont lieu à 144 s en moyenne. Refait à 180 s par `pipelines/etude_evenements_hockeynation.py` : 1 égalisation sur 27 retraits à 2 buts
(0 sur 12 sans retrait). Un retrait coûte des buts, pas des points (la différence de buts au classement n'est pas sourcée) : garder
« toujours ». Rapport à jour : `docs/etudes/2026-11-30-hockeynation-evenements.md`.

Étude, lecture seule. Source : `silver.hn_api` route `/game/:id`, dernière capture de chaque match au statut `ended` : **158 matchs** (nos 7 équipes et leurs adversaires, toutes saisons en base), événements `Pull`, `Back On Ice`, `Goal`. Requêtes de ce tour (connecteur Supabase).
Version du moteur : non connue (aucune date de patch du moteur Hockey Nation en base) ; les 158 matchs sont mélangés.

## 1. Ce qui se passe pendant le retrait (du `Pull` au premier but, retour du gardien ou fin de période)
| retard au retrait | retraits | secondes restantes (moy.) | but pour (6 contre 5) | but encaissé (filet vide) | rien |
|---|---|---|---|---|---|
| 1 but | 38 | 103 | 4 (10,5 %) | 8 | 26 |
| 2 buts | 36 | 144 | 2 (5,6 %) | 13 (36 %) | 21 |

## 2. Remonter au score, à 120 s de la fin (équipe menée, avec ou sans retrait ensuite)
| retard à 120 s | retrait | équipes-matchs | égalisent avant 60:00 | buts pour / match | buts contre / match |
|---|---|---|---|---|---|
| 1 | non | 18 | 4 (22 %, IC95 9–45 %) | 0,28 | 0,17 |
| 1 | oui | 35 | 4 (11 %, IC95 5–26 %) | 0,11 | 0,34 |
| 2 | non | 11 | 0 | 0,09 | 0,09 |
| 2 | oui | 25 | 0 (IC95 0–13 %) | 0,12 | 0,40 |

## 3. Lecture
- **Retard de 2 buts** : sur 36 retraits observés, aucune équipe n'a remonté ; le retrait fait passer les buts encaissés de 0,09 à 0,40 par match. Le gain est nul dans la base, le coût est la différence de buts. Verdict : retirer le gardien à 2 buts de retard ne rapporte rien (confiance moyenne : n = 36, IC95 des remontées 0–10 %).
- **Retard de 1 but** : 11 % d'égalisation avec retrait contre 22 % sans ; les intervalles se chevauchent : indéterminé (n trop petit). Biais possible : les équipes qui retirent sont peut-être les plus faibles.
- Que la différence de buts départage au classement : **non sourcé** (aucune ligne dans les skills ni dans `resume.md`).

## 4. Ce qui prouverait que c'est faux
Une remontée de 2 buts après retrait dans les prochains matchs en base, ou une source (règles du jeu, développeur) qui dit que le moteur augmente fortement le volume offensif à 6 contre 5.
