# Day 35 — Database Backup and Restore Log

**Date:** 29 December 2026

## Backup

- Source database: `ragdb`
- Backup file: `backups/day35/hr-policy-rag-2026-12-29.dump`
- Format: PostgreSQL custom format
- Backup size: 1.2 MB
- Archive validation: Passed (`pg_restore --list`)
- Archive entries: 72

## Restore test

- Target: Fresh isolated container `day35-restore-test`
- Target database: `ragdb_restore_test`
- PostgreSQL image: `pgvector/pgvector:pg17`
- Restore command: `pg_restore -U raguser -d ragdb_restore_test`
- Restore result: Completed without errors.

## Verification

- Application tables restored: 12
- Tables owned by: `raguser`
- `vector` extension: Present
- Vector extension version: `0.8.7`
- `plpgsql` extension: Present
- Table listing: Passed
- Extension verification: Passed

## Outcome

**PASS — Backup successfully restored into a fresh, isolated PostgreSQL
database and its tables and required vector extension were verified.**

The original `ragdb` database was not overwritten.

## Limitations

This test verifies database structure and extension restoration.
Application-level data checks and a full application recovery test
against the restored database have not yet been performed.
