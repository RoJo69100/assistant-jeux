-- Appliqué le 30/12/2026, accord de l'utilisateur (carte « Supprimer »). Ne pas rejouer.
-- Supprime la copie à majuscules de chaque message présent sous les deux casses (la copie en minuscules reste), puis renomme en
-- minuscules les messages qui n'existaient que sous la casse à majuscules : 4 025 supprimés, 204 renommés, puis VACUUM FULL.
-- Immuabilité levée pour cette seule transaction ; un compte différent annule tout.
set local lock_timeout = '10s';
alter table bronze.discord_messages disable trigger discord_messages_immutable;

do $$
declare n_suppr bigint; n_renom bigint;
begin
  delete from bronze.discord_messages d
  where d.game <> lower(d.game)
    and exists (select 1 from bronze.discord_messages m
                where bronze.discord_cle(m.game, m.channel, m.author, m.posted_local, m.content_sha256)
                    = bronze.discord_cle(lower(d.game), d.channel, d.author, d.posted_local, d.content_sha256));
  get diagnostics n_suppr = row_count;
  update bronze.discord_messages set game = lower(game) where game <> lower(game);
  get diagnostics n_renom = row_count;
  if n_suppr <> 4025 or n_renom <> 204 then
    raise exception 'annulé : % supprimés et % renommés au lieu de 4025 et 204', n_suppr, n_renom;
  end if;
end $$;

alter table bronze.discord_messages enable trigger discord_messages_immutable;
