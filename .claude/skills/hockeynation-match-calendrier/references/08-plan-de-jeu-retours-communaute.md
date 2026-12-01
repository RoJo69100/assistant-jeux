## [Discord, lu le 2026-12-01] Plan de jeu : ce que disent le développeur et les joueurs

Lecture ciblée de `bronze.discord_messages` (Hockey Nation) : 756 messages sur 155 826 contiennent un mot du plan de jeu ou du moteur
(tempo, mentality, pressure, aggression, shift length, pull goalie, power play, penalty kill, engine, xG, game plan, tactic) ; lus :
les 57 des comptes officiels (hnadmin, d0ghouse) et les 67 des joueurs depuis 2025 de plus de 50 caractères. Le reste (avant 2025,
non officiel) n'est pas lu. **Aucun effet chiffré d'un réglage n'est donné par le développeur** ; les avis de joueurs sont des
retours d'expérience, à tester, jamais des règles.

### Officiel
- Le plan de jeu définit un style et des ajustements selon le temps, le score et les lignes sur la glace. [hnadmin #general 2022-06-30]
- Une instruction de ligne d'attaque vaut aussi pour les paires de défense quand cette ligne est sur la glace (« Forward Line 1, High
  Aggressive » = toutes les paires en agressif avec la L1). [hnadmin 2025-06-16 ; d0ghouse 2023-11-27]
- Chaque point de condition perdu réduit l'efficacité d'autant (80 % de condition = 80 % d'efficacité) ; la durée des présences se règle
  par ligne pour les joueurs à endurance haute ou basse. [d0ghouse 2022-07-29]
- Présence normale : 41-49 s ; avec les réglages par défaut, les premières lignes reprennent la glace plus souvent (la L1 a le plus de
  minutes). Un réglage d'équipe « long » s'applique à toutes les lignes. [d0ghouse 2022-11-14, 2023-06-06]
- Le type de tir dépend de la situation (supériorité, filet vide) et des instructions du plan de jeu, pas encore du joueur. [hnadmin 2024-06-20]
- Une bonne défense améliore les stats du gardien : joueurs défensifs, coachs défensifs et/ou réglages du plan de jeu. [d0ghouse 2025-04-09]
- Les 4 notes du jeu de puissance donnent une note 0-100 utilisée par le moteur. [hnadmin 2024-03-25]
- Le plan de jeu PRO est chargé par défaut dans les tournois. [hnadmin 2025-05-30]

### Joueurs (à tester, non officiel)
- Supériorité : mentalité offensive, car les unités d'infériorité adverses jouent souvent défensif [roadiculous 2026-07-19] ;
  « offensive, fast, high pressure » avec unités tireur-passeur-tireur et passeur-tireur [c0ntrail 2026-07-19].
- Agressivité haute mauvaise quand la discipline (DSC) est la plus faible compétence de l'équipe. [c0ntrail 2026-08-29]
- « Plus de succès avec des réglages normaux qu'offensifs ou défensifs. » [a_ferk 2026-06-22] ; « dès que je quitte l'ultra défensif,
  mon équipe s'effondre » [heymelo27 2026-05-21] : avis opposés, aucun chiffre.
- Le gardien pèse peu sur le % d'arrêts (45 OVR à 88,9 % contre 80 OVR à 89,6 %). [beanz6969 2026-03-26]
- Les amicaux (exhibition) servent à essayer des réglages. [krusher_kev 2026-10-05]

### Joueurs avant 2025 (lu le 2026-12-01 : 130 messages de plus de 60 caractères, filtre plan de jeu / moteur ; moteur plus ancien)
- Tempo rapide : demande du patinage (SKA), et du passing pour bien lancer l'attaque [c0ntrail 2022-07-29 ; doomsdayvhl 2023-02-12] ;
  tempo lent en début de match pour garder de l'énergie [kubko14 2022-11-14].
- Durée des présences **par ligne** : raccourcir celle des lignes à faible endurance (4e ligne, 3e paire), les autres jouent plus
  [erzac, kubko14 2022-11-14] — rejoint l'officiel (d0ghouse 2022-07-29).
- Agressivité en supériorité : 1 à 3 buts encaissés en infériorité adverse par match [initialdd 2023-02-22] ; agressivité basse :
  environ 1 pénalité par match [bfine 2023-01-25].
- Pression sur le palet basse pour les unités à défense faible, réglée par ligne [rjs_lu_ridware_rangers 2024-12-19/20] ; la pression
  irait avec le talent Power et la discipline [mr.president13 2023-11-28].
- Mentalité défensive : moins de tirs pour, sans défense meilleure [kenvald 2022-07-03, premier mois du plan de jeu].
- Des instructions contradictoires : la dernière de la liste gagne (officiel, voir `07-…`). Retrait du gardien à 2 buts : remontées
  rares mais réelles [jakobii 2023-03-01, thisseemsfishy 2023-03-01].
Non lus : les messages courts (60 caractères ou moins) et ceux qui ne parlent que de supériorité/infériorité, xG ou « tactic » sans réglage.
