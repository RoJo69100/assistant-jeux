#!/usr/bin/env python
"""Lit la page « Manual HPC » de Team Soccer (Centre de Haute Performance), exportée le 30/12 par l'utilisateur : texte brut, tel qu'en base.

  python -I pipelines/manuel_hpc_teamsoccer.py     affiche les pages trouvées, la plus récente d'abord ; n'écrit rien

Une fois le barème compris (combien de TSC pour quel niveau de joueur), note le nombre visé dans outputs/teamsoccer/hpc-bareme.json :
  {"lu_le": "AAAA-MM-JJ", "tsc_vises": 150, "donne": "un jeune à 90 en Conduite"}     (150 et 90 : exemple)
`tsc_vises` = total de la saison, TSC déjà versés compris. Le plan dit alors combien verser, quel club et quand ; jamais sans son accord.
"""
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))

MOTIF = "manual|manuel|hpc|high.?performance|haute.?performance"
JOURS = 45                       # choisi : même durée que les autres pages lues par le plan
CARACTERES = 12000               # choisi : une page d'aide entière
# La page du site (texte et tableaux) et les réponses de l'API dont l'adresse parle du centre.
REQUETE = f"""select to_char(captured_at at time zone 'Europe/Paris', 'DD/MM HH24:MI') as quand, source, coalesce(source_url, page_url) as adresse,
       payload->>'title' as titre, left(coalesce(payload->>'text', payload->>'body'), {CARACTERES}) as texte
from bronze.raw_pages
where game = 'teamsoccer' and captured_at > now() - interval '{JOURS} days'
  and (page_url ~* '{MOTIF}' or source_url ~* '{MOTIF}' or payload->>'title' ~* '{MOTIF}'
       or (source = 'dom' and payload->>'text' ~* 'manual.{{0,20}}(hpc|high.?performance)'))
order by (source = 'dom') desc, captured_at desc limit 12"""
COURRIEL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def main(executer=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    vus = set()
    for quand, source, adresse, titre, texte in executer(REQUETE)[1]:
        texte = COURRIEL.sub("[adresse masquée]", texte or "")
        if texte in vus:                       # la même page exportée deux fois
            continue
        vus.add(texte)
        print(f"===== {quand} ({source}) {titre or ''} {adresse}\n{texte}\n")
    if not vus:
        print("Aucune page « Manual HPC » en base : elle est à exporter depuis le jeu, menu Haute Performance.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
