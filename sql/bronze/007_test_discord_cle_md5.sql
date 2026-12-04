-- (c) Test de 007_discord_cle_md5.sql : s'exécute en une instruction ; le bloc lève toujours une exception finale, donc tout est annulé.
-- Attendu dans le message d'erreur : « TEST OK : présent ignoré (0), nouveau inséré (1) ». Toute autre sortie = échec.
do $$
declare
  deja integer;
  neuf integer;
begin
  -- un message déjà présent (copie d'une ligne existante, même clé) est ignoré
  insert into bronze.discord_messages (game, guild, channel, author, posted_local, posted_at, payload, content_sha256, source_file)
  select game, guild, channel, author, posted_local, posted_at, payload, content_sha256, 'test-annule'
  from bronze.discord_messages limit 1
  on conflict (bronze.discord_cle(game, channel, author, posted_local, content_sha256)) do nothing;
  get diagnostics deja = row_count;

  -- un nouveau message passe
  insert into bronze.discord_messages (game, guild, channel, author, posted_local, posted_at, payload, content_sha256, source_file)
  select game, guild, channel, author, posted_local, posted_at, payload, 'test-nouveau-' || content_sha256, 'test-annule'
  from bronze.discord_messages limit 1
  on conflict (bronze.discord_cle(game, channel, author, posted_local, content_sha256)) do nothing;
  get diagnostics neuf = row_count;

  raise exception 'TEST %: présent ignoré (%), nouveau inséré (%)', case when deja = 0 and neuf = 1 then 'OK' else 'ECHEC' end, deja, neuf;
end $$;
