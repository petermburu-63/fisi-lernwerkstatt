-- Normalisiertes SQLite-Verlaufsschema fuer Labs 03, 04 und 07.
-- Erfordert SQLite >= 3.37 (STRICT-Tabellen, z. B. Ubuntu 22.04+/24.04+).

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK (
        kind IN ('backup_manifest', 'ssh_auth', 'policy_check')
    ),
    host TEXT NOT NULL,
    source_path TEXT NOT NULL,
    captured_at TEXT NOT NULL
) STRICT;

CREATE INDEX IF NOT EXISTS idx_runs_kind_host_time
    ON runs (kind, host, captured_at, id);

CREATE TABLE IF NOT EXISTS backup_files (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    rel_path TEXT NOT NULL,
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    PRIMARY KEY (run_id, rel_path)
) STRICT;

CREATE TABLE IF NOT EXISTS ssh_ip_events (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    source_ip TEXT NOT NULL,
    failed_count INTEGER NOT NULL CHECK (failed_count >= 0),
    distinct_users TEXT NOT NULL,
    PRIMARY KEY (run_id, source_ip)
) STRICT;

CREATE TABLE IF NOT EXISTS ssh_accepted_logins (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    source_ip TEXT NOT NULL,
    username TEXT NOT NULL,
    method TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS policy_results (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    rule_key TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PASS', 'FAIL', 'REVIEW')),
    actual_json TEXT NOT NULL,
    expected_json TEXT NOT NULL,
    PRIMARY KEY (run_id, rule_key)
) STRICT;
