-- 29/12/2026, accord de l'utilisateur : ancienne table des matchs Dugout (32 914 lignes, 24 Mo, sans écriture depuis le 11/04/2026).
-- Exportée avant suppression (dépôt privé assistant-jeux-sauvegardes, dossier dugout/) ; restauration : voir docs/sauvegarde.md.
do $$ begin
  if (select count(*) <> 32914 or max(id) <> 32914 from public.dugout_matches) then raise exception 'dugout_matches a changé depuis l''export'; end if;
end $$;
drop view public.analyse_tactique_dugout;
drop table public.dugout_matches;
