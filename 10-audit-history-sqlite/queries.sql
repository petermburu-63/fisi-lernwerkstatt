-- Beispielabfragen fuer die Verlaufs- und Driftanalyse in SQLite.
-- Aufruf z. B.: sqlite3 history.db < queries.sql

-- 1) Alle erfassten Prueflaeufe (neueste zuerst)
SELECT id, kind, host, captured_at, source_path
FROM runs
ORDER BY captured_at DESC, id DESC;

-- 2) Datei-Drift zwischen den letzten zwei Backup-Snapshots je Host
WITH ranked AS (
    SELECT
        id,
        host,
        captured_at,
        ROW_NUMBER() OVER (
            PARTITION BY host ORDER BY captured_at DESC, id DESC
        ) AS rn
    FROM runs
    WHERE kind = 'backup_manifest'
),
prev_files AS (
    SELECT r.host, bf.rel_path, bf.sha256
    FROM ranked r
    JOIN backup_files bf ON bf.run_id = r.id
    WHERE r.rn = 2
),
curr_files AS (
    SELECT r.host, bf.rel_path, bf.sha256
    FROM ranked r
    JOIN backup_files bf ON bf.run_id = r.id
    WHERE r.rn = 1
)
SELECT c.host, 'ADDED' AS change_type, c.rel_path
FROM curr_files c
LEFT JOIN prev_files p ON p.host = c.host AND p.rel_path = c.rel_path
WHERE p.rel_path IS NULL
UNION ALL
SELECT p.host, 'REMOVED' AS change_type, p.rel_path
FROM prev_files p
LEFT JOIN curr_files c ON c.host = p.host AND c.rel_path = p.rel_path
WHERE c.rel_path IS NULL
UNION ALL
SELECT c.host, 'MODIFIED' AS change_type, c.rel_path
FROM curr_files c
JOIN prev_files p ON p.host = c.host AND p.rel_path = c.rel_path
WHERE c.sha256 <> p.sha256
ORDER BY 1, 2, 3;

-- 3) Wiederholungstaeter ueber mehrere SSH-Log-Exporte
SELECT
    e.source_ip,
    SUM(e.failed_count) AS total_failed,
    COUNT(DISTINCT e.run_id) AS seen_in_runs,
    COUNT(DISTINCT r.host) AS affected_hosts,
    MAX(r.captured_at) AS last_seen
FROM ssh_ip_events e
JOIN runs r ON r.id = e.run_id
GROUP BY e.source_ip
HAVING total_failed >= 5
ORDER BY total_failed DESC, e.source_ip ASC;

-- 4) Richtlinien-Rueckschritte (PASS -> FAIL/REVIEW) mit LAG()
WITH history AS (
    SELECT
        r.host,
        pr.rule_key,
        r.captured_at,
        pr.status,
        LAG(pr.status) OVER (
            PARTITION BY r.host, pr.rule_key
            ORDER BY r.captured_at, r.id
        ) AS prev_status
    FROM policy_results pr
    JOIN runs r ON r.id = pr.run_id
    WHERE r.kind = 'policy_check'
)
SELECT host, rule_key, prev_status, status, captured_at
FROM history
WHERE prev_status = 'PASS' AND status IN ('FAIL', 'REVIEW')
ORDER BY captured_at DESC, host, rule_key;
