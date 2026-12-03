-- Migration n° 1 (docs/etudes/2026-12-03-migration-bv-match-report.md), exécutée le 03/12/2026 sur accord écrit de l'utilisateur
-- (nom Supabase : bv_match_report_materialisee). gold.bv_match_report lit la vue matérialisée gold.bv_match_report_m ;
-- core.rafraichir_vues la rafraîchit après gold.bv_matchs_autres. Retour en arrière : section du même nom dans l'étude.
-- Lecteurs protégés contre une vue périmée : conseils_basketvibe.garantir_vue_fraiche (rapport_match_basketvibe.lire_donnees).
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
