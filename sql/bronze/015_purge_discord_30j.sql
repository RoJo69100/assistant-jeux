-- Appliqué le 30/12/2026, accord de l'utilisateur. Ne pas rejouer.
-- Messages Discord de plus de 30 jours, sauf développeurs, messages cités par docs/fiches/fmp et repères d'extraction (kb.ingest_cursor).
-- Sauvegarde vérifiée avant : run 52736599725 (49 704 en base = sauvegardés). Puis : vacuum full bronze.discord_messages.
set local lock_timeout = '10s';
alter table bronze.discord_messages disable trigger discord_messages_immutable;

do $$
declare n bigint;
begin
  delete from bronze.discord_messages d
  where d.posted_at < '2026-11-30 12:00:00+00'
    and lower(regexp_replace(d.author, ' \(pinned\)$', '')) not in
        ('vachacz','derbymanager','crowfan65','rowdy1102','fodwolf','hnadmin','nicmo7829','gazellemag','fractalsage')
    and d.id not in (417973, 417999, 418014, 418024)
    and not exists (select 1 from kb.ingest_cursor k where k.source = 'bronze.discord_messages' and k.last_id = d.id::text);
  get diagnostics n = row_count;
  if n <> 35843 then
    raise exception 'annulé : % supprimés au lieu de 35843', n;
  end if;
end $$;

alter table bronze.discord_messages enable trigger discord_messages_immutable;
