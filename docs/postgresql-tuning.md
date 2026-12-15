# PostgreSQL 18.7 / 32 KiB: configuring and tuning FOD

[Home](../README.md) · [Polski](postgresql-tuning.pl.md) · [Parameters](parameters.md) · [Profiles](profiles.md) · [Installation](linux-installation.md)

Applies to FOD 3.5.22, schema 44, reference PostgreSQL 18.7 with BLCKSZ=32 KiB.
18.7 is a pinned reference, not a claim that it is the latest security fix.
Follow the [upgrade guide](upgrades.md) for subsequent updates. Distinguish
correctness requirements from illustrative tuning candidates; these parameter
combinations have not been newly benchmark-qualified.

## 32 KiB geometry

```bash
docker pull ghcr.io/stachwk/postgres-18-fod-32k:18.7
# For native builds, use pg_config from the same server installation.
pg_config --version
pg_config --configure
```

```sql
SHOW server_version_num; -- reference: 180007
SHOW block_size;         -- 32768
SHOW wal_block_size;     -- separate WAL geometry
SHOW wal_segment_size;
SELECT pg_is_in_recovery();
SHOW transaction_read_only;
```

PostgreSQL 32 KiB is built with `--with-blocksize=32`, not a GUC or initdb
option. Never start an 8 KiB data directory with a 32 KiB binary. Create a
separate cluster and migrate logically; pg_upgrade cannot change BLCKSZ.
Physical standbys require compatible geometry. FOD's logical storage block
is separate: new filesystems default to 32768 bytes, existing filesystems
retain persisted geometry. Inspect with `mkfs.fod status`.

For example, 32768 shared buffers represent 1 GiB at 32 KiB but 256 MiB at
8 KiB. Use explicit MB/GB units for memory and compare byte counts, not raw
page counts. A larger page does not guarantee a fourfold speedup.

## PostgreSQL settings applied by FOD

FOD configures and validates its own physical connections; do not impose
these session values on unrelated applications in postgresql.conf.

| Session setting | Applied / required value |
| --- | --- |
| TimeZone | UTC |
| default_transaction_isolation / transaction_isolation | read committed |
| statement_timeout | 0 |
| lock_timeout | 0 |
| standard_conforming_strings | on |
| idle_in_transaction_session_timeout | 0 |
| synchronous_commit | separate FOD INI policy; keep on |

FOD rejects mismatches in required session values. It warns if
`max_connections < pool_max_connections + 2`, fsync or full_page_writes
are off. It does not execute ALTER SYSTEM, edit global configuration or
restart the server automatically. Check role-level transaction_timeout and
idle_session_timeout as well; do not assume FOD resets them. Short timeouts
can interrupt work or pooled connections.

## Safe PostgreSQL starting point

Keep fsync, full_page_writes, synchronous_commit, autovacuum and track_counts
on. Keep FOD synchronous_commit=on. Do not trade durability for throughput
in production. Synchronize clocks on all FOD hosts and PostgreSQL primary
candidates using NTP. Writes and locks must use one authoritative writable
primary (including HA/proxy entrypoints), not independent writable masters.

Illustrative candidates for a **dedicated PostgreSQL server**, not validated
performance presets. Use the actual memory allocation/limit, accounting
for other processes and containers.

| Setting | 8 GiB / 2–4 CPU / HDD | 16 GiB / 4–8 CPU / SSD | Purpose / measure |
| --- | --- | --- | --- |
| shared_buffers | 1GB | 4GB | PG cache, reads/evictions, OS memory |
| effective_cache_size | 4GB | 10GB | Planner estimate, not allocated RAM |
| work_mem | 4MB | 8MB | Per sort/hash and worker, temporary bytes and RAM |
| maintenance_work_mem | 256MB | 512MB | Vacuum and index maintenance |
| autovacuum_work_mem | 128MB | 256MB | Per vacuum worker RAM |
| autovacuum_max_workers | 2 | 3 | Dead tuples, backlog, storage load |
| max_connections | 64* | 64* | All FOD pools and other clients |
| max_parallel_workers | 2 | 4 | CPU and parallel query cost |
| max_parallel_workers_per_gather | 1 | 2 | Actual plans using parallelism |
| max_wal_size | 2GB | 4GB | Checkpoint frequency and WAL space |
| checkpoint_timeout | 15min | 15min | I/O spikes and recovery duration |
| checkpoint_completion_target | 0.9 | 0.9 | Checkpoint write pacing |
| wal_compression | off | lz4** | WAL/FPI volume vs CPU |
| random_page_cost | 4 | 1.5** | Query plan cost, not SSD speed |
| effective_io_concurrency | 1 | 16** | Storage latency and queue depth |
| maintenance_io_concurrency | 1 | 16** | Maintenance I/O |

\* Four pools of 10 connections account for 40, plus reserve for other
clients, monitoring and administration. Account for each endpoint, additional
pools, replication, reserved connection slots and observed peak backends.
The FOD check for one pool is 12, not an instance capacity recommendation.
64 is illustrative.

\** A/B candidates; inspect supported WAL compression methods in
pg_settings.enumvals. Start with current settings and vary one at a time.
max_wal_size is a soft limit; also account for retained WAL from replication
slots and archiving. Memory calculations must account for multiple work_mem
nodes, hash_mem_multiplier, parallel workers, autovacuum and the OS.
Avoid swap and OOM.

## FOD settings with 32 KiB logical blocks

Values are from the shipped 3.5.22 example INI unless labelled optional.
They are not universal optima. Changing a request size does not change
FOD or PostgreSQL storage geometry.

| [fod] setting | Example | Meaning and tuning direction |
| --- | --- | --- |
| fuse_event_threads | 8 | Default 8 since 3.5.21, range 2–256; 1 rejected. Raise only with measured queues and available PG capacity. |
| fuse_max_write_bytes | 1MiB | Up to 32 aligned full blocks per request; kernel can limit it. |
| fuse_max_readahead_bytes | 512KiB | Kernel readahead ceiling, separate from FOD prefetch. |
| pool_max_connections | 10 | Pool connection capacity, not a throughput guarantee. |
| task_read_active_limit / task_write_active_limit | 0 / 4 | Local task gates; zero disables limit. |
| pg_write_transaction_limit / pg_control_transaction_limit | 4 / 2 | Separate write/control transaction gates; do not replace the pool or guarantee free connections. |
| pg_payload_in_flight_limit_bytes | 64MiB | Process-local logical persist admission budget; zero disables, an oversize request runs alone. Not an RSS limit. |
| persist_buffer_chunk_blocks | 128 | 4 MiB full batch; test 64/128/256 = 2/4/8 MiB. Larger batches increase memory and transaction duration. |
| persist_block_transport | copy_binary_staging | Default transport; avoid legacy_hex without specific reason. |
| write_flush_threshold_bytes | 64MiB | Automatic flush threshold; zero disables threshold only, not normal fsync. |
| workers_read / workers_write | 4 / 4 | Tune worker parallelism together with task, transaction and pool limits. |
| workers_read_min_blocks / workers_write_min_blocks | 8 / 8 | 256 KiB full-block threshold. |
| read_cache_blocks | 1024 | 32 MiB logical ordinary read cache; zero disables both read and recent-write caches. |
| recent_write_cache_max_bytes | optional 64MiB | Independent retention budget; omitted uses legacy entry limit (1024 read-cache blocks imply up to 512 MiB of full recent-write blocks); zero disables recent-write. Not total RSS. |
| read_ahead_blocks / sequential_read_ahead_blocks | 4 / 8 | 128/256 KiB windows; reduce for random access if justified. |
| direct_io_read_prefetch_blocks | 512 | 16 MiB sequential direct I/O range; zero disables. |
| synchronous_commit | on | PostgreSQL durability policy; retain on. |
| lock_backend / lock_lease_ttl_seconds / lock_heartbeat_interval_seconds | postgres_lease / 30 / 10 | Central coordination; do not tune leases simply for throughput. |
| data_object_swap_cleanup | immediate | Default overwrite cleanup; deferred is not a general performance profile. |

For a memory-constrained client, consider explicit recent_write_cache_max_bytes=64MiB
as a starting candidate; measure post-write RSS/PSS. Payload retention
after trimming is bounded, not allocations held by active readers or all
process memory. Check queueing, persist durations and heartbeats before
raising write concurrency. A transient busy heartbeat lock is not by itself
lease loss; do not ignore expiry, fencing errors or EBUSY. Do not select
local memory locks for multi-host coordination. See [configuration](configuration.md)
for strict cross-mount consistency and caching implications. Use the
[example INI](../examples/fod_config.example.ini) and [profiles](profiles.md).
Startup-only changes require controlled remount.

## PostgreSQL 18 I/O and planning

Inspect io_method, io_workers, io_max_concurrency, io_combine_limit and
io_max_combine_limit. Worker-based I/O is a starting point; io_uring requires
build support and must not be assumed present. This is separate from FUSE.
Tune effective_io_concurrency and maintenance_io_concurrency only if measured
I/O and plans justify it. Use explicit units for combined I/O sizes.
Compare plan_cache_mode auto with generic/custom alternatives for representative
parameters. Check plans before changing random_page_cost. EXPLAIN ANALYZE
executes the statement; use isolated data for write experiments.
Monitor autovacuum/analyze and TOAST activity during repeated overwrites;
select per-table tuning only after identifying the affected relation.
Do not disable autovacuum or freeze protection.

## Applying and checking changes

```sql
SELECT name, setting, unit, context, source, pending_restart
FROM pg_settings
WHERE name IN (
 'block_size','wal_block_size','shared_buffers','effective_cache_size',
 'work_mem','maintenance_work_mem','autovacuum_work_mem','autovacuum_max_workers',
 'autovacuum_worker_slots','max_connections','max_worker_processes',
 'max_parallel_workers','max_parallel_workers_per_gather',
 'fsync','full_page_writes','synchronous_commit','wal_compression','wal_buffers',
 'max_wal_size','checkpoint_timeout','checkpoint_completion_target',
 'random_page_cost','effective_io_concurrency','maintenance_io_concurrency',
 'io_method','io_workers','io_max_concurrency','io_combine_limit','io_max_combine_limit',
 'plan_cache_mode','transaction_timeout','idle_session_timeout',
 'autovacuum','track_counts','track_io_timing','track_wal_io_timing',
 'shared_preload_libraries','pg_stat_statements.track'
) ORDER BY name;
```

Use pg_settings.context: postmaster requires restart, sighup reload,
user/superuser may allow session SET with proper permissions, backend /
superuser-backend normally requires new connections. A psql SET does not
change separate FOD sessions. Verify source and pending_restart afterwards.

Example postgresql.conf fragment for a 16 GiB SSD test server:

```conf
fsync = on
full_page_writes = on
synchronous_commit = on
autovacuum = on
track_counts = on
shared_buffers = 4GB
effective_cache_size = 10GB
work_mem = 8MB
maintenance_work_mem = 512MB
autovacuum_work_mem = 256MB
max_connections = 64
max_wal_size = 4GB
checkpoint_timeout = 15min
checkpoint_completion_target = 0.9
```

Qualify this example; do not apply every change at once to production.
Back up configuration. For Docker Compose append `-c name=value` arguments
to the existing primary.command; preserve replication options. Command-line
settings override config files. Preserve existing shared_preload_libraries
when adding extensions. Check container memory and /dev/shm, especially
for parallel queries. Schedule restarts with clients cleanly stopped; never
delete database volumes as a tuning action.

## Before/after measurements

For diagnostics enable track_io_timing and track_wal_io_timing and optionally
add pg_stat_statements to shared_preload_libraries while preserving other
entries. Restart as required and create the extension in the monitored
database. pg_stat_statements.track=all is a reference diagnostic setting.
Measure instrumentation overhead and protect query text and credentials.

```sql
SELECT * FROM pg_stat_io ORDER BY backend_type, object, context;
SELECT * FROM pg_stat_wal;
SELECT * FROM pg_stat_checkpointer;
SELECT state, wait_event_type, wait_event, count(*)
FROM pg_stat_activity WHERE datname=current_database()
GROUP BY 1,2,3 ORDER BY 4 DESC;
SELECT datname, blks_read, blks_hit, temp_bytes, deadlocks
FROM pg_stat_database WHERE datname=current_database();
SELECT schemaname, relname, n_live_tup, n_dead_tup, last_autovacuum,
       autovacuum_count, last_autoanalyze
FROM pg_stat_user_tables WHERE schemaname='fod' ORDER BY n_dead_tup DESC;
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;
SELECT n.nspname, c.relname, age(c.relfrozenxid) AS xid_age
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname IN ('fod','pg_toast')
  AND c.relkind IN ('r','m','t') AND c.relfrozenxid <> '0'::xid
ORDER BY xid_age DESC LIMIT 20;
```

In PG18 WAL writes, sync counts and timing are in pg_stat_io for object='wal',
not the old pg_stat_wal columns. Compare deltas without resetting global
statistics. Monitor WAL retention and replica replay lag, iostat/vmstat,
FOD RSS/PSS, queues/errors and p95/p99 read/write/fsync latency.
In pg_stat_statements compare calls, total_exec_time, mean_exec_time,
wal_bytes and block counts for actually dominant queries.

Use an isolated database/filesystem with constant version, geometry,
durability, data size and client count. Separate warm/cold-ish cache,
sequential, random/mixed and metadata workloads. Repeat at least 3–5 times,
return to baseline and verify SHA-256 after remount. Reject throughput
improvements that compromise durability, lease/fencing correctness,
error rate, tail latency, memory retention or vacuum progress.
Keep the prior configuration if results are inconclusive.

## PostgreSQL 18 references

[Build geometry](https://www.postgresql.org/docs/18/install-make.html) ·
[Memory and I/O](https://www.postgresql.org/docs/18/runtime-config-resource.html) ·
[WAL and checkpoints](https://www.postgresql.org/docs/18/runtime-config-wal.html) ·
[Vacuum](https://www.postgresql.org/docs/18/runtime-config-vacuum.html) ·
[Session settings](https://www.postgresql.org/docs/18/runtime-config-client.html) ·
[PG18 statistics](https://www.postgresql.org/docs/18/monitoring-stats.html) ·
[pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html).
