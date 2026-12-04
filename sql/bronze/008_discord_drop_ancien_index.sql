-- (d) Supprime l'ancien index unique (game, channel, author, posted_local, content_sha256) de bronze.discord_messages (≈ 37,7 Mo).
-- À n'exécuter qu'après 007_discord_cle_md5.sql appliqué et son test (007_test_discord_cle_md5.sql) affichant « TEST OK ».
-- Nom réel relevé en base le 04/12 (nom automatique de PostgreSQL tronqué à 63 caractères).
alter table bronze.discord_messages drop constraint if exists discord_messages_game_channel_author_posted_local_content_s_key;
