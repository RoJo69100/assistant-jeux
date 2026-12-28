-- 28/12 : une recherche de prospects par classe (Sr, Jr, JC Fr) a la même adresse /prospect_results ; silver.hw_pages ne
-- garde que la dernière et les précédentes disparaissaient. Ici : toutes les recherches des 7 jours qui précèdent la plus
-- récente, une ligne par joueur (nom + ville), la plus récente gagne. 7 jours : délai de redemande de la page.
create or replace view silver.hw_prospects with (security_invoker = true) as
with p as (
  select captured_at, payload from bronze.raw_pages
  where game = 'hardwood' and source = 'dom' and page_type = 'prospect_results'
    and coalesce(payload->>'title', '') !~* '^(Just a moment|Un instant)'
), l as (
  select distinct on (r->>3, r->>6) p.captured_at, r
  from p
  cross join lateral jsonb_array_elements(p.payload->'tables'->0->'rows') r
  where jsonb_array_length(r) >= 13 and p.captured_at > (select max(captured_at) from p) - interval '7 days'
  order by r->>3, r->>6, p.captured_at desc
)
select captured_at, (r->>0)::int as search_rank, r->>1 as class, r->>3 as prospect,
       nullif(r->>4, '')::numeric as height_m, r->>5 as pos, r->>6 as hometown,
       trim(split_part(r->>6, ',', 2)) as state,
       (r->>7)::int as si, (r->>8)::int as pot, nullif(r->>9, '')::int as stars,
       r->>10 as top_skills, r->>11 as hs_stats, r->>12 as college_list,
       coalesce(array_length(regexp_split_to_array(nullif(r->>12, ''), '\),\s*'), 1), 0) as teams_interested,
       substring(r->>12 from 'Eureka \( ?✔? ?([A-Za-z+]+)\)') as our_interest,
       (r->>12) ~ 'Eureka \( ?✔' as we_offered,
       (select count(*) from regexp_matches(coalesce(r->>12, ''), '\(\s*✔?\s*High', 'g')) as teams_high
from l;
