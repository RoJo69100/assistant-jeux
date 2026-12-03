# Migration proposée n° 1 : `gold.bv_match_report` lue depuis une vue matérialisée — NON EXÉCUTÉE

À n'exécuter que sur un accord écrit de l'utilisateur. Source : section « Durée réelle du passage » de
`docs/etudes/2026-12-03-couche-donnees.md` (matérialisation n° 3).

## Ce qui change
- Nouvelle vue matérialisée `gold.bv_match_report_m` : le corps actuel de `gold.bv_match_report`, copié tel quel par
  `pg_get_viewdef` au moment de la migration (aucun texte réécrit à la main).
- `gold.bv_match_report` reste une **vue**, même nom, mêmes colonnes, mêmes droits : `select * from gold.bv_match_report_m`.
  Ses trois lecteurs (`gold.bv_daily_alerts`, `gold.bv_match_factors_by_result`, `gold.bv_next_opponents`) ne sont pas touchés.
- La définition d'origine est gardée dans le commentaire de la vue matérialisée : le retour en arrière la relit, à l'octet près.
- `core.rafraichir_vues` rafraîchit la nouvelle vue matérialisée après `gold.bv_matchs_autres`.

## Contrôle avant (lecture seule)
```sql
select count(*) as n, count(distinct fixture_id) as n_distinct from gold.bv_match_report;  -- attendu : n = n_distinct (89 le 03/12)
```
Si `n <> n_distinct`, ne pas exécuter : l'index unique (requis par `refresh … concurrently`) échouerait.

## Migration (nom : `bv_match_report_materialisee`)
```sql
do $mig$
declare def text := pg_get_viewdef('gold.bv_match_report'::regclass, true);
begin
  execute 'create materialized view gold.bv_match_report_m as ' || def;
  execute format('comment on materialized view gold.bv_match_report_m is %L', 'DEFINITION_ORIGINE ' || def);
end $mig$;
create unique index bv_match_report_m_fixture on gold.bv_match_report_m (fixture_id);
grant select on gold.bv_match_report_m to assistant_ro;
create or replace view gold.bv_match_report as select * from gold.bv_match_report_m;

do $f$
declare src text := pg_get_functiondef('core.rafraichir_vues'::regproc);
        ancre text := $a$vue := 'gold.bv_matchs_autres'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;$a$;
begin
  if position(ancre in src) = 0 then raise exception 'ancre absente de core.rafraichir_vues : migration annulée'; end if;
  execute replace(src, ancre, ancre || $b$
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_match_report_m;
  vue := 'gold.bv_match_report_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;$b$);
end $f$;
```

## Contrôle après (lecture seule)
```sql
-- 1. Même contenu que la définition d'origine (0 et 0 attendus) :
do $c$ declare d text := substr(obj_description('gold.bv_match_report_m'::regclass, 'pg_class'), 20); n1 bigint; n2 bigint;
begin
  execute 'select count(*) from ((' || rtrim(d, '; ') || ') except (select * from gold.bv_match_report_m)) x' into n1;
  execute 'select count(*) from ((select * from gold.bv_match_report_m) except (' || rtrim(d, '; ') || ')) x' into n2;
  raise notice 'écarts : % / %', n1, n2;
end $c$;
-- 2. Re-mesure (EXPLAIN ANALYZE) : gold.bv_match_report, gold.bv_match_factors_by_result, gold.bv_daily_alerts — cible < 10 s chacune.
-- 3. select * from core.rafraichir_vues(true);  -- la ligne gold.bv_match_report_m apparaît avec sa durée.
```

## Retour en arrière
Un seul bloc, qui relit la définition d'origine gardée en commentaire (`substr(…, 20)` retire le préfixe `DEFINITION_ORIGINE `) :
```sql
do $r$
declare d text := substr(obj_description('gold.bv_match_report_m'::regclass, 'pg_class'), 20);
        src text := pg_get_functiondef('core.rafraichir_vues'::regproc);
        bloc text := $b$
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_match_report_m;
  vue := 'gold.bv_match_report_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;$b$;
begin
  if d is null or d = '' then raise exception 'définition d''origine introuvable : retour annulé'; end if;
  execute 'create or replace view gold.bv_match_report as ' || d;   -- la vue relit à nouveau silver
  execute replace(src, bloc, '');                                    -- le rafraîchissement ne cite plus la vue matérialisée
  execute 'drop materialized view gold.bv_match_report_m';           -- plus aucun objet n'en dépend
end $r$;
```
Après le retour : re-mesurer `gold.bv_match_report` (≈ 14 à 16 s attendus, comme le 03/12).

## Risques
- Données d'un match exporté après le dernier rafraîchissement absentes du rapport jusqu'au rafraîchissement suivant :
  le rapport d'après-match doit passer après `core.rafraichir_vues` (déjà déclenché par le passage quotidien) ; sinon il
  dirait « aucun match » (LookupError), jamais un faux chiffre.
- `core.rafraichir_vues` dure ~15 s de plus (durée de la vue mesurée le 03/12 : 14,4 à 16,3 s) ; elle dure aujourd'hui 7 min 26 s.
