# 10-audit-history-sqlite

Normalisierter SQLite-Verlaufsspeicher (nur Python-Standardbibliothek + `sqlite3`), der Ergebnisse aus **Lab 03**, **Lab 04** und **Lab 07** zusammenführt und echte SQL-Driftanalysen ermöglicht.

## Schema & SQL-Konzepte

- `STRICT`-Tabellen mit Fremdschlüsseln (`ON DELETE CASCADE`) und `CHECK`-Einschränkungen (`schema.sql`)
- `WAL`-Modus für robuste Lesezugriffe bei dateibasierten Datenbanken
- 100 % parametrisierte Abfragen (`?`-Platzhalter)
- CTEs + `UNION ALL` für Backup-Drift (`ADDED` / `MODIFIED` / `REMOVED`)
- Fensterfunktionen (`LAG()`, `ROW_NUMBER()`) zur Erkennung von `PASS -> FAIL`-Rückschritten (`queries.sql`)
- Wiederverwendung des Lab-03-Parsers über `importlib` statt kopierter Regex-Logik

## Ausführen

```bash
python3 history_store.py ingest-manifest ../manifest.json --db history.db --host srv01
python3 history_store.py drift --db history.db --host srv01

python3 history_store.py ingest-ssh ../03-ssh-log-analyzer/sample_auth.log --db history.db --host srv01
python3 history_store.py top-ssh --db history.db --min-total 5

python3 ../07-bsi-grundschutz-check/check_orp4.py ../07-bsi-grundschutz-check/sample_policy_strong.json --json > policy_run.json
python3 history_store.py ingest-policy policy_run.json --db history.db --host srv01
python3 history_store.py regressions --db history.db --host srv01
```

Eigene SQL-Abfragen lassen sich jederzeit direkt mit `sqlite3 history.db < queries.sql` ausführen. Lokale `*.db`-Dateien sind in `.gitignore` ausgeschlossen.
