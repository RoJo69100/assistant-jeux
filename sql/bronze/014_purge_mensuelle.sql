-- 30/12/2026 (accord de l'utilisateur, « oui prepare et fait ») : purge mensuelle automatique des pages de match BasketVibe.
-- Appelée par le workflow de sauvegarde APRÈS le push vérifié (sauvegarde_bronze.py --purger), avec le dernier id sauvegardé.
-- Supprimé : la règle de sql/bronze/011 (plus de 30 jours, hors preview et match-tactics), et seulement les captures présentes
-- dans silver.bv_fixture_api_t (permanente, sql/core/053). Une purge par mois au plus (heure de Paris), notée au journal ;
-- la vérification de la sauvegarde lit ce journal. Pas de VACUUM FULL : la place libérée est réutilisée, la table cesse de grossir.
-- ARRÊT : drop function public.purger_pages_match(text, bigint, boolean);  (le journal reste, export_bronze le lit)

create table if not exists bronze.purge_journal (
  purge_at   timestamptz not null default now(),
  table_name text not null,
  id_max     bigint not null,
  lignes     integer not null
);
alter table bronze.purge_journal enable row level security;
revoke all on bronze.purge_journal from public, anon, authenticated;
grant select on bronze.purge_journal to assistant_ro;
drop policy if exists assistant_ro_select on bronze.purge_journal;
create policy assistant_ro_select on bronze.purge_journal for select to assistant_ro using (true);

create or replace function public.purger_pages_match(p_token text, p_id_max bigint, p_simuler boolean default true)
returns jsonb
language plpgsql security definer set search_path = '' set lock_timeout = '10s' as $$
declare
  ids bigint[]; n integer := 0; deja boolean;
begin
  if p_token is null or not exists (
    select 1 from bronze.export_tokens
    where token_sha256 = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and revoked_at is null
  ) then
    raise exception 'jeton invalide' using errcode = '28000';
  end if;
  if p_id_max is null or p_id_max < 0 then
    raise exception 'p_id_max doit être un entier >= 0' using errcode = '22023';
  end if;
  perform pg_advisory_xact_lock(7140014);
  select exists (select 1 from bronze.purge_journal j
    where date_trunc('month', j.purge_at at time zone 'Europe/Paris') = date_trunc('month', now() at time zone 'Europe/Paris'))
    into deja;
  select coalesce(array_agg(r.id), '{}') into ids from bronze.raw_pages r
   where r.game = 'basketvibe' and r.source = 'api' and r.source_url ~ '/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/'
     and r.source_url !~ '/(preview|match-tactics)([?].*)?$' and r.captured_at < now() - interval '30 days'
     and r.id <= p_id_max
     and exists (select 1 from silver.bv_fixture_api_t t where t.capture_id = r.id);
  if p_simuler then
    return jsonb_build_object('lignes', cardinality(ids), 'deja_ce_mois', deja, 'simulation', true);
  end if;
  if not deja and cardinality(ids) > 0 then
    alter table bronze.raw_pages disable trigger raw_pages_immutable;
    delete from bronze.raw_pages where id = any(ids);
    get diagnostics n = row_count;
    alter table bronze.raw_pages enable trigger raw_pages_immutable;
    insert into bronze.purge_journal (table_name, id_max, lignes) values ('raw_pages', p_id_max, n);
  end if;
  return jsonb_build_object('lignes', n, 'deja_ce_mois', deja, 'simulation', false);
end $$;

revoke all on function public.purger_pages_match(text, bigint, boolean) from public, authenticated;
grant execute on function public.purger_pages_match(text, bigint, boolean) to anon, service_role;

-- export_bronze de sql/bronze/005, le comptage rendant en plus les lignes purgées par le journal
create or replace function public.export_bronze(p_token text, p_table text, p_apres_id bigint, p_limite integer)
returns jsonb
language plpgsql stable security definer set search_path = '' set statement_timeout = '25s' as $$
declare
  r jsonb;
  n integer := least(greatest(coalesce(p_limite, 0), 0), 5000);
begin
  if p_token is null or not exists (
    select 1 from bronze.export_tokens
    where token_sha256 = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and revoked_at is null
  ) then
    raise exception 'jeton invalide' using errcode = '28000';
  end if;
  if p_table not in ('raw_pages', 'discord_messages') then
    raise exception 'table non exportable : %', p_table using errcode = '22023';
  end if;
  if p_apres_id is null or p_apres_id < 0 then
    raise exception 'p_apres_id doit être un entier >= 0' using errcode = '22023';
  end if;

  if n = 0 then
    if p_table = 'raw_pages' then
      select jsonb_build_array(jsonb_build_object('n', count(*), 'purgees', (select coalesce(sum(lignes), 0)
        from bronze.purge_journal where table_name = 'raw_pages' and id_max <= p_apres_id))) into r
      from bronze.raw_pages where id <= p_apres_id;
    else
      select jsonb_build_array(jsonb_build_object('n', count(*))) into r from bronze.discord_messages where id <= p_apres_id;
    end if;
  elsif p_table = 'raw_pages' then
    -- plafond d'octets (payload comprimé cumulé, au moins une ligne) : 5000 pages de 40 Ko saturent la mémoire de l'API (522 le 2026-11-16)
    select coalesce(jsonb_agg(to_jsonb(z.x) order by z.id), '[]'::jsonb) into r
    from (select y.id, y, sum(pg_column_size(y.payload)) over (order by y.id) - pg_column_size(y.payload) as avant
          from (select * from bronze.raw_pages where id > p_apres_id order by id limit n) y) z(id, x, avant)
    where z.avant < 3000000;
  else
    select coalesce(jsonb_agg(to_jsonb(z.x) order by z.id), '[]'::jsonb) into r
    from (select y.id, y, sum(pg_column_size(y.payload)) over (order by y.id) - pg_column_size(y.payload) as avant
          from (select * from bronze.discord_messages where id > p_apres_id order by id limit n) y) z(id, x, avant)
    where z.avant < 3000000;
  end if;
  return r;
end $$;
