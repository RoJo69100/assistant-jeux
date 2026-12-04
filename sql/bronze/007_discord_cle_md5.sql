-- Bronze : index unique des messages Discord sur un hash md5 de la clé (04/12/2026, décision de l'utilisateur : ne rien purger).
-- Ancien index unique (game, channel, author, posted_local, content_sha256) = 37,7 Mo ; nouvel index sur md5(clé) ≈ 9 Mo (≈ −29 Mo).
-- Même sémantique : deux messages sont en conflit si et seulement si leurs cinq champs sont égaux (séparateur chr(31), md5 sans collision connue).
-- À exécuter instruction par instruction (CREATE INDEX CONCURRENTLY refuse un bloc de transaction), dans cet ordre :
--   (a) fonction + index unique (cette migration) ; si des doublons de clé existent, la création échoue : les lister, ne rien supprimer ;
--   (b) ingest_discord_messages : ON CONFLICT cible le nouvel index (cette migration) ;
--   (c) test en transaction annulée (007_test_discord_cle_md5.sql) ;
--   (d) seulement ensuite, 008_discord_drop_ancien_index.sql.

-- (a)
create or replace function bronze.discord_cle(p_game text, p_channel text, p_author text, p_posted_local text, p_sha text)
returns text language sql immutable parallel safe as $$
  select md5(p_game || chr(31) || p_channel || chr(31) || p_author || chr(31) || p_posted_local || chr(31) || p_sha)
$$;

create unique index concurrently if not exists discord_messages_cle_md5
  on bronze.discord_messages (bronze.discord_cle(game, channel, author, posted_local, content_sha256));

-- (b) seule voie d'insertion : public.ingest_discord_messages (pipelines/import_discord.py) ; seul changement : la cible du ON CONFLICT.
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
  select i->>'game', i->>'guild', i->>'channel', i->>'author', i->>'posted_local',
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
