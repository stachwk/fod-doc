# Monitoring FOD and PostgreSQL

[Home](../README.md) · [Polski](monitoring.pl.md) · [Troubleshooting](troubleshooting.md)

Baseline: FOD source 3.4.676, schema 44. Verify the installed version.
This guide uses host and PostgreSQL observations, not a promised FOD metrics API.

## Client and mount

Check the expected mount identity using `findmnt -T /mnt/fod`, then check service state and logs. A directory or running process alone is not proof of readiness. Use a known read-only canary on a responsive mount; do not write into the underlying directory. Use `FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status` for schema readiness. Adapt paths. Preserve logs on EIO, unexpected EROFS or ownership failure. Do not retry uncertain writes blindly.

Record per-client RSS, CPU, operation latency (p50/p95/p99), throughput and error counts. Separate metadata, read, write and fsync latency, warm and cold cache. Monitor container memory limits as well as host memory. Cache block counts times persisted FOD block size estimate payload only, not RSS. Compare pool_max_connections, pg_write_transaction_limit, pg_control_transaction_limit and pg_payload_in_flight_limit_bytes with workload demand; do not assume these settings are live counters. See [parameters](parameters.md).

## Shared ownership

PostgreSQL is the authority for shared coordination. Monitor renewal failures, session loss, rejected ownership and unexpected EBUSY in client logs. For PostgreSQL POSIX lock leases, lock_heartbeat_interval_seconds defaults to 10 s and lock_lease_ttl_seconds to 30 s; use effective configuration. These values do not define every session or ownership timeout. Investigate missed renewals promptly; expiry alone does not establish fencing. Never delete lease or session rows to clear an alert. Confirm old primary isolation before promotion. No stable internal-table query or exporter is assumed here.

## PostgreSQL read-only checks

Use a dedicated monitoring role with appropriate pg_monitor privileges; do not expose credentials or raw query text. Run on the intended database (PostgreSQL 16–18 views used below). The last query is primary-only. Sample counters periodically and compute deltas only across unchanged stats_reset; do not reset counters for monitoring. Missing or NULL replication rows are not zero lag.
```sql
SELECT pg_is_in_recovery(), current_setting('transaction_read_only');
SELECT state, wait_event_type, wait_event, count(*)
FROM pg_stat_activity WHERE datname=current_database()
GROUP BY 1,2,3;
SELECT count(*) FROM pg_stat_activity;
SHOW max_connections;
SELECT pid, now()-xact_start AS age, pg_blocking_pids(pid) AS blockers
FROM pg_stat_activity WHERE datname=current_database()
AND xact_start IS NOT NULL AND pid<>pg_backend_pid()
ORDER BY xact_start;
SELECT pg_database_size(current_database());
SELECT wal_bytes, stats_reset FROM pg_stat_wal;
SELECT archived_count, failed_count, last_failed_time FROM pg_stat_archiver;
-- On primary / Na primary:
SELECT state, sync_state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)
AS replay_gap_bytes FROM pg_stat_replication;
```

Track database and WAL filesystem free space separately, including tablespaces and retained WAL from replication slots. Inspect pg_replication_slots and pg_stat_user_tables for retention and dead tuples, and age(datfrozenxid) in pg_database relative to server vacuum settings. Database size is not FOD logical quota. On responsive mounts compare df -h with database-host capacity. A time since last replay can grow on an idle standby without backlog; use LSN differences and expected replica connectivity.

## Initial alert policy (illustrative, not FOD defaults)

| Signal | Warning | Critical |
|---|---|---|
| Filesystem space used | 80% | 90% or projected exhaustion before intervention |
| Server connections / max_connections | 70% sustained | 85% sustained or admission failures |
| Operation p95 | 2x workload baseline for 5 min | 5x or application SLO breached |
| Ownership / renewal | missed renewal | session loss or uncertain authority |
| Required replica | lag above deployment budget | unavailable or RPO breached |
| Mount / schema | repeated transient errors | expected mount absent, incompatible schema, unexpected read-only or EIO |

Adjust for reserved connections, growth rate, workload and RPO. Suggested sampling: 30–60 s for capacity and database counters; event-driven logs for lease failures. A 60-second poll cannot reliably detect a 30-second lease expiry in advance. Critical integrity alarms need immediate investigation, not automatic unfencing or failover.

Collect timestamped client/DB observations on every affected host. Stop new writes when authority or integrity is uncertain. See [backup and recovery](backup-recovery.md). SQL and thresholds require validation in your deployment; no live benchmark is claimed.

PostgreSQL reference: [Monitoring database activity](https://www.postgresql.org/docs/18/monitoring-stats.html).
