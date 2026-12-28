-- 28/12 : la proposition sortait du cinq des titulaires de toute la saison (McCormick, McDowell, Young) pour un écart de
-- plus/minus ou de note. Ordre de choix, à chaque case, parmi les boursiers valides du poste :
--   1. 1er rang : le titulaire de la saison à son poste (GS d'au moins la moitié des matchs joués par l'équipe) ;
--   2. le joueur déjà saisi dans cette case ;
--   3. note + plus/minus, comme avant.
-- Un titulaire blessé, redshirt ou parti n'est plus candidat : le remplaçant suit les règles 2 et 3.
create or replace view gold.hw_depth_suggest with (security_invoker = true) as
WITH RECURSIVE slots AS (
  SELECT row_number() OVER (ORDER BY d.d, p_1.o) AS k, d.d AS depth, p_1.pos,
         CASE WHEN p_1.pos = ANY (ARRAY['PF'::text, 'C'::text]) THEN 'Grand'::text ELSE p_1.pos END AS grp
  FROM (VALUES ('PG'::text,1), ('C'::text,2), ('PF'::text,3), ('SF'::text,4), ('SG'::text,5)) p_1(pos, o),
       generate_series(1, 3) d(d)
), saison AS MATERIALIZED (
  SELECT name, gs, max(g) OVER () AS matchs FROM silver.hw_player_stats WHERE name NOT IN ('Total', 'Opponents')
), cand AS MATERIALIZED (
  SELECT n.player_id, n.name, n.grp, n.note, sl.pos AS slot_pos,
         (left(r.name, 1) || '. '::text) || substr(r.name, strpos(r.name, ' '::text) + 1) AS court,
         COALESCE(r.pos = sl.pos AND s.gs > 0 AND s.gs * 2 >= s.matchs, false) AS titulaire,
         n.note + 0.5 + COALESCE(st.plus_minus, 0::numeric) / 20.0 AS adj
  FROM gold.hw_player_group_notes n
  JOIN silver.hw_roster r ON r.player_id = n.player_id
  CROSS JOIN (VALUES ('PG'::text), ('SG'::text), ('SF'::text), ('PF'::text), ('C'::text)) sl(pos)
  LEFT JOIN silver.hw_management m ON m.player_id = n.player_id
  LEFT JOIN silver.hw_player_stats st ON st.name = ((left(r.name, 1) || '. '::text) || substr(r.name, strpos(r.name, ' '::text) + 1))
  LEFT JOIN saison s ON s.name = st.name
  WHERE NOT r.injured AND COALESCE(m.red_shirt, 'non'::text) <> 'oui'::text AND n.height_ok
    AND n.grp = CASE WHEN sl.pos = ANY (ARRAY['PF'::text, 'C'::text]) THEN 'Grand'::text ELSE sl.pos END
    AND COALESCE(r.positions, ''::text) ~ (('(^|\s)'::text || sl.pos) || '(\s|$)'::text)
), saved AS MATERIALIZED (
  SELECT dc.depth, dc.pos, dc.short_name, dc.injured FROM silver.hw_depth_chart dc
), pick(k, used, depth, pos, player_id, name, note, mastery) AS (
  SELECT 0::bigint, ARRAY[]::integer[], NULL::integer, NULL::text, NULL::integer, NULL::text, NULL::numeric, NULL::text
  UNION ALL
  SELECT s.k, p_1.used || c.player_id, s.depth, s.pos, c.player_id, c.name, c.note, 'maîtrisé'::text
  FROM pick p_1
  JOIN slots s ON s.k = (p_1.k + 1)
  LEFT JOIN LATERAL (
    SELECT c_1.player_id, c_1.name, c_1.note
    FROM cand c_1
    WHERE c_1.slot_pos = s.pos AND (c_1.player_id <> ALL (array_remove(p_1.used, NULL::integer)))
    ORDER BY (s.depth = 1 AND c_1.titulaire) DESC,
             EXISTS (SELECT 1 FROM saved v WHERE v.depth = s.depth AND v.pos = s.pos AND v.short_name = c_1.court) DESC,
             c_1.adj DESC
    LIMIT 1) c ON true
)
SELECT p.depth, p.pos, p.name AS propose, p.note, p.mastery,
       sv.short_name || CASE WHEN sv.injured THEN ' (blessé)'::text ELSE ''::text END AS actuel,
       CASE
         WHEN p.name IS NULL AND p.depth = 1 THEN '🟥 aucun boursier valide'::text
         WHEN p.name IS NULL THEN '— vide (un joueur peut doubler deux postes)'::text
         WHEN COALESCE(sv.short_name, '-'::text) = '-'::text THEN '🟧 à saisir'::text
         WHEN sv.short_name <> ((left(p.name, 1) || '. '::text) || substr(p.name, strpos(p.name, ' '::text) + 1)) OR sv.injured THEN '🟧 à changer'::text
         ELSE '✔'::text
       END AS controle
FROM pick p
LEFT JOIN saved sv ON sv.depth = p.depth AND sv.pos = p.pos
WHERE p.k > 0
ORDER BY p.depth, CASE p.pos WHEN 'PG' THEN 1 WHEN 'SG' THEN 2 WHEN 'SF' THEN 3 WHEN 'PF' THEN 4 ELSE 5 END;
