---
name: fmp-aujourdhui
description: FMP (Football Manager Project) — que faire aujourd'hui : plan du jour des deux clubs (Chomelix, Ben Ahmed) depuis la fiche, le registre, les résultats et le calendrier. Pour « que faire FMP », « reprenons FMP », « exports FMP » ou plan du jour FMP.
---

# FMP — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action** : `python -I pipelines/aujourdhui_fmp.py` (délai 150 s). **Sa sortie est la réponse, telle quelle**, affichée une seule fois et en dernier (après la page et l'envoi sur main). Elle refait aussi la fiche des deux clubs et écrit `outputs/fmp/que-faire-AAAA-MM-JJ.md`.
2. Si elle imprime « Page à publier avant de répondre » : mets à jour l'artifact à l'adresse donnée avec `outputs/fmp/pages/fiche.html`, puis `python -I pipelines/fiche_fmp.py --publiee <adresse>` (la réponse cite déjà cette adresse : ne relance pas la commande).
3. Puis : `git add outputs/fmp && git commit -m "FMP : que faire du jour" && python -I pipelines/fusion_main.py`.
- « exports » : même commande avec `--exports` (écrit `outputs/fmp/exports-AAAA-MM-JJ.md`).
- Tâche planifiée « FMP plan du jour », 00:51 (Paris), session neuve : liste des exports, attente du « fait » (= exports faits, rien au registre), puis le plan.
- « fait », « X est fait » : écrire une ligne « - … fait » avec l'équipe dans `outputs/fmp/fait-AAAA-MM-JJ.md` (skill `deja-fait`), puis relancer.

## Ce que la commande applique (`pipelines/test_aujourdhui_fmp.py`)
- Deux clubs, Chomelix avant Ben Ahmed ; compositions et tactique dans la fiche, jamais dans la réponse.
- Actions = tableaux « À faire » de la fiche ; déclarées faites au registre du jour : elles ne reviennent pas.
- Une page non reçue est nommée dans « Exports à faire » ; rien n'est deviné à sa place. Accueil de plus de 48 h : redemandé.
- Aucun achat, vente ou enchère sans accord écrit. Une page relevée avant aujourd’hui dont la fiche tire des actions est redemandée.
