-- Purge du 29/12/2026 (accord de l'utilisateur : carte « Purger les 2 713 », puis « go ») : pages de match BasketVibe de plus de
-- 30 jours, hors preview et match-tactics (lues par le calendrier et les saisies). Copie permanente : sql/core/053.
-- Sauvegarde : run 52544562486. Vérifié avant sur copie locale (vues, plan, fiches, rapports). Déjà appliqué : ne pas rejouer.
begin;
set local lock_timeout = '10s';
alter table bronze.raw_pages disable trigger raw_pages_immutable;
do $$
declare ids bigint[]; h text; n bigint;
begin
  select array_agg(id order by id), md5(string_agg(id::text, ',' order by id)) into ids, h from bronze.raw_pages
   where game='basketvibe' and source='api' and source_url ~ '/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/'
     and source_url !~ '/(preview|match-tactics)([?].*)?$' and captured_at < '2026-11-29 13:41:25+00';
  if h is distinct from 'd220debd42436146b40f7832f64bec0c' then
    raise exception 'purge annulée : ensemble différent (% lignes)', coalesce(array_length(ids,1),0);
  end if;
  delete from bronze.raw_pages where id = any(ids);
  get diagnostics n = row_count;
  if n <> 2713 then raise exception 'purge annulée : % lignes au lieu de 2713', n; end if;
end $$;
alter table bronze.raw_pages enable trigger raw_pages_immutable;
commit;
