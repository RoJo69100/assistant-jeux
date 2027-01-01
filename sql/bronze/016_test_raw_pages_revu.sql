-- Test de 016_raw_pages_revu.sql : le bloc lève toujours une exception finale, donc tout est annulé.
-- Attendu dans le message d'erreur : « TEST OK : premier (1), renvoi (0), même contenu 3 jours plus tard (1) ».
do $$
declare
  jeton constant text := 'jeton-test-annule';
  article jsonb := '{"game":"test-annule","page_type":"training","page_url":"u","source":"api","source_url":"/t",
                     "captured_at":"2026-12-29T09:19:00Z","payload":{"focus":1}}';
  premier int; renvoi int; revu int;
begin
  insert into bronze.ingest_tokens (token_sha256, label) values (encode(sha256(convert_to(jeton, 'UTF8')), 'hex'), 'test-annule');
  premier := public.ingest_raw_pages(jeton, jsonb_build_array(article));
  renvoi := public.ingest_raw_pages(jeton, jsonb_build_array(article));
  revu := public.ingest_raw_pages(jeton, jsonb_build_array(article || '{"captured_at":"2027-01-01T13:33:00Z"}'));
  raise exception 'TEST %: premier (%), renvoi (%), même contenu 3 jours plus tard (%)',
    case when premier = 1 and renvoi = 0 and revu = 1 then 'OK' else 'ECHEC' end, premier, renvoi, revu;
end $$;
