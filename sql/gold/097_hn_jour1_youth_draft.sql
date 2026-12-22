-- Jour 1 de la saison Hockey Nation = date de la Youth Draft (jour 63, /draft-center/draft scheduledAt) - 62 jours [G:Calendar].
-- Corrige le calcul par la fenêtre d'échanges : son horodatage passe du jour 35 au jour 61 en cours de saison (22/12 : J33 au lieu de J59).

create or replace view gold.hn_today with (security_invoker = true) as
with s as (select * from silver.hn_season limit 1),
d as (select s.season, s.phase, (s.draft_at at time zone 'Europe/Paris')::date - 62 as day1, s.next_event, s.next_event_at,
             s.draft_at, s.last_capture from s)
select d.season, d.phase, d.day1, (now() at time zone 'Europe/Paris')::date as today,
       (now() at time zone 'Europe/Paris')::date - d.day1 + 1 as season_day,
       (select string_agg('J' || c.day || ' (' || to_char(d.day1 + c.day - 1, 'DD/MM') || ') : ' || c.event, ' ; ' order by c.day)
        from gold.hn_calendar c where c.day between (now() at time zone 'Europe/Paris')::date - d.day1 + 1
                                            and (now() at time zone 'Europe/Paris')::date - d.day1 + 1) as today_events,
       (select 'J' || c.day || ' (' || to_char(d.day1 + c.day - 1, 'DD/MM') || ') : ' || c.event
        from gold.hn_calendar c where c.day > (now() at time zone 'Europe/Paris')::date - d.day1 + 1 order by c.day limit 1) as next_calendar_event,
       d.next_event, d.next_event_at at time zone 'Europe/Paris' as next_event_paris,
       (d.last_capture at time zone 'Europe/Paris') as last_capture_paris
from d;

create or replace view adapt.hockeynation_season with (security_invoker = true) as
select
  'hockeynation'::text                                        as game,
  s.season::text                                              as season_id,
  (s.draft_at at time zone 'Europe/Paris')::date - 62  as day1,
  63                                                          as days_total,
  s.phase                                                     as phase,
  jsonb_build_object('trade_window_ts', s.trade_window_ts, 'draft_at', s.draft_at,
                     'last_capture', s.last_capture)          as extras
from silver.hn_season s;
