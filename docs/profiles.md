# FOD configuration profiles

[Home](../README.md) · [Polski](profiles.pl.md) · [Parameter reference](parameters.md)

Applies to source **3.4.676**, schema **44**. All profiles are **illustrative candidates for validation**, not benchmark-qualified recommendations. No new benchmarks or mounted tests have been run for these combinations. Verify compatibility with the installed release. The published 3.5.22 image is available; profile combinations remain illustrative. See [joint PostgreSQL and FOD tuning](postgresql-tuning.md).

## Choosing a profile

Download the [complete example INI with profiles](../examples/fod_config.profiles.ini), or append the [profile sections alone](../examples/profiles.ini) once to a copy of your own INI. Do not overwrite an existing production file. Configure [database], the real endpoint and a securely supplied password; verify database name, version and permissions. A profile overrides base [fod], not [database], [logging], [fod-indexer] or persisted geometry. Only one profile is selected; profiles do not inherit from one another. Unlisted keys remain from the base.

Set `profile = balanced` in `[fod]` or select explicitly at startup. The example requires an already initialized intended database and an empty mount directory; it does not initialize the database.

```bash
fod-bootstrap --config /etc/fod/fod_config.ini --mountpoint /mnt/fod --profile balanced
```

CLI takes precedence when selecting the profile. With `env_first_than_ini=true` (default), environment variables can override individual settings. Verify effective role, read-only state, strict I/O, FUSE sizes and limits in startup logs. A profile name alone is not evidence that its settings took effect. Close files and shut down the current mount cleanly before changing profiles.

## Settings comparison

| Profile | Cache blocks | Flush | Payload budget | Persist blocks | Threads | Read-only |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `balanced` | 1024 | 64MiB | 64MiB | 128 | 8 | false |
| `low_memory` | 256 | 16MiB | 16MiB | 32 | 4 | false |
| `bulk_write` | 512 | 128MiB | 128MiB | 256 | 8 | false |
| `read_heavy` | 4096 | 32MiB | 64MiB | 128 | 8 | false |
| `strict_multi_host` | 0 | 64MiB | 64MiB | 128 | 8 | false |
| `archive` | 512 | 64MiB | 64MiB | 128 | 4 | true |
| `readonly_replica` | 512 | 64MiB | 64MiB | 128 | 4 | true |

At a 32 KiB FOD block size, 256/1024/4096 cache blocks represent 8/32/128 MiB of payload; 32/128/256 persist blocks represent 1/4/8 MiB. These are logical values, not RAM limits. Buffers can coexist, and a request exceeding the payload budget may be admitted alone.

## `balanced`

General-purpose starting point using the example's main tuning values, with explicit writable primary and automatic runtime failover disabled.

## `low_memory`

Reduces cache capacity, flush threshold, prefetch, batch size and concurrent work. Expect potentially more database round trips and earlier flushes. Not a hard process-memory limit; measure RSS under concurrent writes.

## `bulk_write`

Candidate for sequential large-file writes. Larger batches and flush threshold may amortize overhead but retain more pending data and increase memory use and flush latency. Keep synchronous_commit=on; test fsync and competing operations.

## `read_heavy`

Candidate for repeated reads on a primary, with larger cache and prefetch. May waste memory or bandwidth with random reads; does not make the filesystem read-only or guarantee freshness across mounts.

## `strict_multi_host`

Prioritizes authoritative cross-mount admission over caching. All live mounts of the filesystem must meet strict direct-I/O requirements for fod-copy. Test mmap incompatibility, database load and latency. This is not a proof of complete POSIX or HA correctness.

## `archive`

Read-only access to an existing archive on primary. Populate it separately using a writable mount and tested import procedure. Read-only applies to this mount, not other clients or the database. Not immutable storage or backup retention.

## `readonly_replica`

Read-only replica mount, not read routing on a writable mount. Configure [database] replica_hosts with a verified physical standby of the same cluster. Never initialize or upgrade the standby through this profile. Replay lag remains possible.

Example database section (retain credentials and TLS in the existing section; do not add a second [database] section):

```ini
[database]
# Replace example hostnames with verified endpoints.
primary_hosts = primary.example.invalid:5432
replica_hosts = standby.example.invalid:5432
```

Remove transitional `hosts` if present. Do not use the profile unless the replica is ready and schema-compatible. Verify writes through the mount are rejected and measure WAL replay lag.

## Shared safeguards and validation

Profiles explicitly retain `synchronous_commit=on`, `default_permissions=true`, `use_fuse_context=true`, `lock_backend=postgres_lease`, immediate object cleanup, an enabled hang guard and disabled writeback cache. All disable runtime failover and writable-mount replica read routing; this is a deliberate conservative choice, not a change to program defaults. Read-only mounts use local memory POSIX locks regardless of the configured backend. They do not replace fencing, backups or HA procedures.

Before use with important data:

1. Start in an isolated environment with a compatible schema; verify actual profile and role.
2. Check reads, writes (writable profiles), fsync, rename, locks and permissions; verify write rejection on read-only mounts.
3. Compare against balanced: throughput, p95 latency, RSS, connections, WAL and replica replay lag.
4. Test competing mounts, connectivity loss and clean shutdown. For strict, check mmap limitations and fod-copy prerequisites.
5. Record results and configuration, test backup/restore. Change one setting at a time; do not call a profile optimal without measurements.
