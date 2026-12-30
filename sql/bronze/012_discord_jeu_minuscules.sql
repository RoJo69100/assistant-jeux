-- 30/12/2026 : le nom du jeu est mis en minuscules à l'insertion (DerbyManager/derbymanager, Hardwood, SixZeroLeague, HockeyNation
-- avaient créé 4 025 doublons). Seule différence avec 007 : lower(i->>'game').
create or replace function public.ingest_discord_messages(p_token text, p_items jsonb)
returns integer
language plpgsql security definer set search_path = '' as $$
declare
  n integer;
begin
  if not exists (
    select 1 from bronze.ingest_tokens
    where token_sha256 = encode(sha256(convert_to(p_token, 'UTF8')), 'hex')
  ) then
    raise exception 'jeton invalide' using errcode = '28000';
  end if;

  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) > 500 then
    raise exception 'p_items doit être un tableau de 500 éléments maximum';
  end if;

  insert into bronze.discord_messages (game, guild, channel, author, posted_local, posted_at, payload, content_sha256, source_file)
  select lower(i->>'game'), i->>'guild', i->>'channel', i->>'author', i->>'posted_local',
         (i->>'posted_at')::timestamptz, i->'payload',
         encode(sha256(convert_to(i->'payload'->>'content', 'UTF8')), 'hex'),
         i->>'source_file'
  from jsonb_array_elements(p_items) as i
  on conflict (bronze.discord_cle(game, channel, author, posted_local, content_sha256)) do nothing;

  get diagnostics n = row_count;
  return n;
end $$;

revoke all on function public.ingest_discord_messages(text, jsonb) from public, authenticated;
grant execute on function public.ingest_discord_messages(text, jsonb) to anon;
