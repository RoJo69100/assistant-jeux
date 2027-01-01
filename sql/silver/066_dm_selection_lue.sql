-- Derby Manager, 31/12/2026 23:45 : une page copiée avant l'affichage de l'onglet Squad a la colonne de sélection vide ;
-- prise telle quelle, la composition enregistrée disparaissait. On lit la dernière page qui montre au moins une sélection.
create or replace view silver.dm_team_src with (security_invoker = true) as
select distinct on (tid) tid as team_id, r.id as capture_id, r.captured_at, r.payload->'tables' as tables,
       regexp_replace(r.payload->>'text', '\s+', ' ', 'g') as text, r.payload->'fields' as fields
from (select substring(page_url from '/teams/(\d+)(?:\?|$)')::int as tid, *
      from bronze.raw_pages where game = 'derbymanager' and source = 'dom' and page_url ~ '/teams/\d+(\?|$)') r
where exists (select 1 from jsonb_array_elements(r.payload->'tables') t
              where t->'headers'->>0 = 'SEL' and t->'headers'->>1 = 'NAME'
                and exists (select 1 from jsonb_array_elements(t->'rows') x where coalesce(x->>8, '') <> '')
                and exists (select 1 from jsonb_array_elements(t->'rows') x where coalesce(x->>0, '') <> ''))
order by tid, r.captured_at desc;
