-- 22/12 : le personnel BasketVibe se lit aussi dans le texte de la page.
create or replace view adapt.basketvibe_staff with (security_invoker = true) as
-- Page Personnel : noms par rôle, sans identifiant ni niveau ; coût par poste dans le skill, pas dans la collecte [M§4.3].
-- Deux sources : l'API (jusqu'au 25/10) et, depuis, le texte de la page (« nom / 10k/ week · effet / Release »). 22/12 : sans le texte,
-- core.staff restait au 25/10 alors que la page était exportée.
with cap as (
  select a.team_id::text as team_id, a.day, a.captured_at, a.body
  from silver.bv_api a
  where a.endpoint ~ '^/teams/[0-9a-f-]{36}/personnel$'
), api as (
  select cap.team_id, cap.day, cap.captured_at, r.role, r.cle, concat_ws(' ', s->>'first_name', s->>'last_name') as name
  from cap
  cross join (values ('doctor_roster', 'medecin'), ('physio_roster', 'kine'),
                     ('psychologist_roster', 'psychologue'), ('marketer_roster', 'marketing')) r(cle, role)
  cross join lateral jsonb_array_elements(cap.body->r.cle) s
), dom as (
  select (select m.team_id::text from silver.bv_my_team m limit 1) as team_id,
         (p.captured_at at time zone 'Europe/Paris')::date as day, p.captured_at, p.payload->>'text' as t
  from bronze.raw_pages p
  where p.game = 'basketvibe' and p.source = 'dom' and p.page_type = 'personnel'
    and p.payload->>'text' like '%Personnel payroll%'
), lu as (
  select d.team_id, d.day, d.captured_at, r.role, r.cle, trim(m[1]) as name
  from dom d
  cross join lateral (values
    ('medecin',     'doctor_roster',       substring(d.t from '\nDoctors\n[^\n]*\n(.*)\nPhysiotherapists\n')),
    ('kine',        'physio_roster',       substring(d.t from '\nPhysiotherapists\n[^\n]*\n(.*)\nPsychologists\n')),
    ('psychologue', 'psychologist_roster', substring(d.t from '\nPsychologists\n[^\n]*\n(.*)\nMarketing specialists\n')),
    ('marketing',   'marketer_roster',     substring(d.t from '\nMarketing specialists\n[^\n]*\n(.*)$'))) r(role, cle, s)
  cross join lateral regexp_matches(r.s, '\n([^\n]+)\n[0-9.]+k/ week · ', 'g') m
), tout as (
  select * from api union all select * from lu
), dernier as (
  select team_id, day, max(captured_at) as captured_at from tout group by 1, 2
)
select distinct
  'basketvibe'::text                              as game,
  t.team_id                                       as team_id,
  t.role || ':' || t.name                         as staff_id,  -- pas d'identifiant dans la collecte
  t.day                                           as day,
  t.name                                          as name,
  t.role                                          as role,
  null::numeric                                   as level,
  null::numeric                                   as salary,
  jsonb_build_object('role_raw', t.cle, 'captured_at', t.captured_at) as extras
from tout t
join dernier d using (team_id, day, captured_at);
