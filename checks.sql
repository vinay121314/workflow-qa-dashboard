WITH duplicates AS (
  SELECT ticket_id FROM tickets WHERE ticket_id <> ''
  GROUP BY ticket_id HAVING count(*) > 1
), findings AS (
  SELECT source_line, 'Missing ticket ID' AS finding FROM tickets WHERE ticket_id = ''
  UNION ALL
  SELECT source_line, 'Duplicate ticket ID' FROM tickets JOIN duplicates USING(ticket_id)
  UNION ALL
  SELECT source_line, 'Missing owner' FROM tickets WHERE owner = ''
  UNION ALL
  SELECT source_line, 'Unrecognized status' FROM tickets
    WHERE status NOT IN ('Queued', 'In progress', 'Complete')
  UNION ALL
  SELECT t.source_line,
    CASE
      WHEN t.evidence_ref = '' THEN 'Missing evidence reference'
      WHEN e.evidence_ref IS NULL THEN 'Evidence record not found'
      WHEN e.ticket_id <> t.ticket_id THEN 'Evidence belongs to a different ticket'
      WHEN e.result <> 'Pass' THEN 'Evidence did not pass'
    END
  FROM tickets t LEFT JOIN evidence e USING (evidence_ref)
  WHERE t.status = 'Complete' AND
    (t.evidence_ref = '' OR e.evidence_ref IS NULL OR e.ticket_id <> t.ticket_id OR e.result <> 'Pass')
)
SELECT t.source_line, t.ticket_id, t.owner, t.status, t.evidence_ref, f.finding
FROM tickets t LEFT JOIN findings f USING(source_line)
ORDER BY t.source_line, f.finding;
