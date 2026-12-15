# Runtime configuration

[Home](../README.md) · [Katalog parametrów (PL)](parameters.pl.md) · [Profile (PL)](profiles.pl.md)

This guide describes the user-facing settings checked against FOD source
version **3.5.10** on **2026-12-10**. The published client image **3.5.22** was verified on 2026-12-15.
The FUSE worker settings below were updated for this release; see the [Docker guide](docker-ghcr.md) for the
published-image status. For server settings, memory and concurrency budgets,
see [PostgreSQL 18.7 / 32 KiB tuning](postgresql-tuning.md). The maintained, password-safe example is
[`fod_config.example.ini`](../examples/fod_config.example.ini).

For a per-key reference including fallback, example value, accepted range,
environment override and operational trade-offs, see [parameter reference](parameters.md)
([Polski](parameters.pl.md)).

For workload-specific starting points, see [configuration profiles](profiles.md)
([Polski](profiles.pl.md)). These are illustrative, not benchmark-qualified.

## Precedence

For mounts through `fod-bootstrap`:

1. `[fod]` supplies persistent settings;
2. a selected `[fod.profile.<name>]` may override base values;
3. `env_first_than_ini` selects which source wins when a setting is present in
   both INI and its matching environment variable;
4. explicit bootstrap CLI options override startup fields they set.

`env_first_than_ini` is a boolean in `[fod]`, defaulting to `true`.
`FOD_ENV_FIRST_THAN_INI` can override this switch itself. With `true`, matching
`FOD_*` variables override base/profile INI values. With `false`, an explicit
value from the selected INI wins; an environment value still applies when that
key is absent from the selected INI. Environment-only controls remain available.
An explicit command-line option has the highest priority. PostgreSQL connection
values, endpoint lists, startup FUSE settings, profile selection, logging paths,
and runtime settings follow the same rule.

## Configuration file selection

The shared configuration resolver checks `FOD_CONFIG` first; an explicitly
set but missing or unreadable file is an error. Without this variable, an
existing explicit file is preferred, followed by `/etc/fod/fod_config.ini`,
`$HOME/.config/fod/fod_config.ini` and the local search directory's
`fod_config.ini`. Individual startup wrappers may supply additional options;
verify the selected file. Editing a different INI does not change the mount.

## Selected live runtime changes

Source 3.4.676 includes the administrative `fod.change` utility and a
running FUSE reload consumer. The PostgreSQL-backed snapshot is distinct
from startup INI/environment precedence. Use the installed utility's
`--help` and confirm the intended database before making changes.
Read-only inspection, if the utility is installed:

```bash
FOD_CONFIG=/etc/fod/fod_config.ini fod.change --list
FOD_CONFIG=/etc/fod/fod_config.ini fod.change --get read_cache_blocks
```

The supported snapshot keys are: `profile`, `log_level`,
`metadata_cache_ttl_seconds`, `statfs_cache_ttl_seconds`, `read_cache_blocks`,
`read_ahead_blocks`, `sequential_read_ahead_blocks`,
`direct_io_read_prefetch_blocks`, `small_file_read_threshold_blocks`,
`workers_read`, `workers_read_min_blocks`, `workers_write`,
`workers_write_min_blocks`, `persist_buffer_chunk_blocks`,
`copy_dedupe_enabled`, `copy_dedupe_min_blocks`, `copy_dedupe_max_blocks`
and `copy_dedupe_crc_table`.

The utility accepts `--set KEY=VALUE` with `--password` (schema-admin
secret); `--sync-config` writes the reloadable snapshot derived from
configuration. Both are database mutations, not local-only edits. Starting with source
3.4.678, both commands require the schema-admin password via `--password`.
Older source 3.4.676 did not check that password for `--sync-config`.
Restrict
database write access and coordinate changes across hosts; the CLI check does not replace database-level authorization. Users with
SQL write privileges on the control tables can bypass CLI checks.
Starting with source 3.4.679, cooperating versions of `fod.change` serialize
snapshot changes through a PostgreSQL transaction lock (15-second lock timeout).
Concurrent `--set` operations read the latest committed snapshot under this
lock; `--sync-config` intentionally replaces the entire reloadable snapshot.
Use compatible administrative tools against the same authoritative primary.
Older tools and direct SQL do not participate in this lock protocol.
Do not place actual secrets in shell history or diagnostic output.
A stored snapshot is not proof every mount has applied it. Verify the
effective behavior and logs on each participating host; no simultaneous
application or live reload of arbitrary INI settings is promised.
Use a controlled remount for settings outside the supported list.

The example configuration is maintained at [`examples/fod_config.example.ini`](../examples/fod_config.example.ini).

## Schema and compatibility

FOD source **3.4.676** requires database schema **44**. Schema compatibility is checked at mount startup. An older client image is not interchangeable with a newer source checkout: verify the client version, database schema and published image tag before upgrading. No configuration switch upgrades the schema implicitly; follow the supported administrative upgrade procedure on an intentionally selected database.

## Program defaults, example values and effective settings

The fallback is used only when no higher-priority setting supplies a value.
The example INI intentionally supplies a balanced starting configuration; it
is not a list of the program's built-in defaults. Effective settings can also
be restricted by the negotiated FUSE capabilities, mount role and consistency
requirements.

| Parameter | Program fallback | Example INI | Effect |
| --- | --- | --- | --- |
| `fuse_event_threads` | 8 | 8 | More callback workers permit greater concurrency, subject to admission limits. |
| `write_flush_threshold_bytes` | 0 | 67108864 (64 MiB) | Zero disables threshold-triggered flushing, not normal flush/fsync handling. |
| `copy_dedupe_min_blocks` | 0 | 16 | Zero behaves as one block when the copy deduplication optimization is enabled. |
| `lock_poll_interval_seconds` | 0.05 s | 0.1 s | Shorter waits increase polling frequency and database load. Must be positive. |
| `task_read_active_limit` | 0 | 0 | Zero disables logical read admission enforcement. |
| `task_write_active_limit` | 0 | 4 | Zero disables logical write/copy admission enforcement. |
| `pg_write_transaction_limit` | 0 | 4 | Zero disables the write transaction gate. |
| `pg_control_transaction_limit` | 0 | 2 | Zero disables the control/lease transaction gate. |
| `pg_payload_in_flight_limit_bytes` | 0 | 64MiB | Zero disables the logical payload byte budget. |
| `pg_endpoint_routing_enabled` | false | true | Enables role-aware endpoint selection. |
| `pg_runtime_failover_enabled` | false | true | Enables bounded primary-target retry only with suitable multi-endpoint routing. |
| `pg_replica_read_routing_enabled` | false | false | Opt-in replica routing; does not establish global cross-mount freshness. |

These are separate limits; disabling one does not disable the others or change
PostgreSQL's authority over shared filesystem operations.

## Storage block geometry

The default storage block size for **newly initialized** FOD filesystems is
32 KiB (`32768` bytes). `fod-rust-mkfs init --block-size` may explicitly select
another supported size at initialization time.

The selected size is persisted per filesystem in `fod.config` under the
`block_size` key. Existing filesystems keep their recorded value, including
historical 4 KiB filesystems; upgrading FOD does not rewrite that geometry.
Changing an existing filesystem to another storage block size requires an
explicit data-format migration/rewrite and must not be treated as a runtime
configuration change.

Any runtime setting expressed in FOD blocks therefore scales in bytes with the
filesystem's persisted `block_size`. Documentation that gives a byte equivalent
for a block-count setting uses the 32 KiB new-filesystem default unless it says
otherwise.

## Buffering and cache settings

Counts expressed in FOD blocks scale with the filesystem's persisted block size.
New filesystems default to 32 KiB blocks; existing filesystems keep their own
value.

| Setting | What enabling or disabling it does |
| --- | --- |
| `read_cache_blocks` | A positive value keeps recently read blocks in FOD's process-local read cache. `0` disables that cache. |
| `recent_write_cache_max_bytes` (`FOD_RECENT_WRITE_CACHE_MAX_BYTES`) | Caps payload capacity retained in FOD's process-local recent-write cache. If unset, the legacy entry-count policy applies; `0` disables this cache without disabling the ordinary read cache; a positive byte size limits retained `Vec` payload capacity after trimming. Changing the value through runtime configuration reload clears this cache. It is not a process RSS limit: an insertion can temporarily exceed the budget, and active readers can keep evicted payloads alive. |
| `read_cache_eviction_policy` | When the FOD read cache is full, `fifo` removes the oldest entry; `lru` removes the least recently used entry. It has no effect when the cache is disabled. |
| `read_ahead_blocks`, `sequential_read_ahead_blocks` | Positive values fetch likely-needed blocks before the next read. `0` disables the respective prefetch window. |
| `direct_io_read_prefetch_blocks` | Adds a sequential range-prefetch window to `fopen_direct_io` reads. `0` disables this extra prefetch; it does not turn off `fopen_direct_io`. |
| `small_file_read_threshold_blocks` | Files no larger than this value use a whole-file read path. `0` disables that optimization and fetches only the requested range. |
| `fopen_direct_io` | `true` bypasses the Linux kernel page cache for FOD file opens. `false` uses the kernel page cache, which can help repeated reads but may retain stale data across mounts longer. |
| `fuse_writeback_cache` | `true` allows the kernel to cache and combine writes before sending them to FOD. `false` disables the FUSE writeback-cache mode so write requests go through the ordinary FUSE path. |
| `fuse_max_write_bytes` | Sets the maximum size of one FUSE write request. Lower values split writes into smaller requests; `0` is invalid. This does not enable or disable a cache. |
| `fuse_max_readahead_bytes` | Caps kernel FUSE readahead. Lower values limit kernel prefetch but leave FOD's internal read-ahead unchanged; `0` is invalid. |
| `write_flush_threshold_bytes` | A positive threshold triggers FOD's automatic flush when buffered dirty data reaches that size. `0` disables threshold-triggered flushing; ordinary close, sync and durability handling remain active. |
| `persist_buffer_chunk_blocks` | Sets the number of blocks grouped into a PostgreSQL persist batch. It cannot be disabled (`> 0` required); larger batches reduce per-batch overhead and use more memory per in-flight write. |
| `pg_payload_in_flight_limit_bytes` | A positive value caps payload bytes admitted to concurrent persist operations. `0` disables this admission budget. A single request larger than the cap is admitted alone. |
| `metadata_cache_ttl_seconds`, `statfs_cache_ttl_seconds` | Positive values keep metadata or filesystem-stat results cached for that many seconds. `0` disables the corresponding cache. |

These are separate layers. For example, `fopen_direct_io=true` bypasses the
kernel page cache but does not disable FOD's read-ahead or PostgreSQL persist
batching. Use zero only where the setting's description says it disables the
feature; several limits require positive values.

## Other runtime settings

The following `[fod]` settings also accept environment overrides. Normally the
name is `FOD_` followed by the uppercase INI key. An important exception is
`force_read_only`, which uses `FOD_RUST_FUSE_READONLY`. Their environment/INI
precedence follows `env_first_than_ini` above.

| Setting | Meaning |
| --- | --- |
| `role` | `auto`, `primary`, or `replica`; selects the mount role and whether writes are permitted. Endpoint role checks still apply. |
| `force_read_only` | Forces a read-only mount (environment: `FOD_RUST_FUSE_READONLY`; fallback and example: `false`). It does not make an unsafe PostgreSQL endpoint safe for writes; `role` and endpoint validation remain authoritative. |
| `selinux`, `acl`, `selinux_context`, `selinux_fscontext`, `selinux_defcontext`, `selinux_rootcontext` | Enable SELinux/ACL behavior or provide optional SELinux mount-context values. Context values are omitted by default so host policy applies. |
| `atime_policy`, `default_permissions`, `lazytime`, `sync`, `dirsync` | Control the corresponding Linux mount/VFS semantics. `atime_policy` accepts `default`, `noatime`, `nodiratime`, `relatime`, or `strictatime`; the remaining values are booleans. |
| `log_level` | Minimum runtime log level: `off`, `error`, `warn`, `info`, `debug`, or `trace`. File destination is configured separately under `[logging]`. |
| `profile` | Optional `[fod]` selector for a named `[fod.profile.<name>]` override section. `FOD_PROFILE` or the explicit bootstrap `--profile` option can select a profile; the CLI option has the highest priority. |
| `use_fuse_context`, `use_rust_fuse` | Select FUSE request-context use and the Rust FUSE frontend. Keep `use_rust_fuse=true` for the supported production path. |
| `pool_max_connections` | Maximum PostgreSQL connections in the configured pool; must be positive. |
| `workers_read`, `workers_read_min_blocks`, `workers_write`, `workers_write_min_blocks` | Worker parallelism and the minimum block span at which the respective worker path is used. Zero workers/minimum is accepted by the runtime; tune together with FUSE and PostgreSQL admission limits. |
| `persist_block_transport` | Selects block persistence transport: `copy_binary_staging` (default), `binary_bytea`, or compatibility mode `legacy_hex`. |
| `data_object_swap_cleanup` | Controls cleanup after a full-overwrite object swap. `immediate` deletes old rows in the write transaction; `deferred` leaves them for the explicit object-GC maintenance path. |
| `synchronous_commit` | PostgreSQL transaction durability setting (`on`, `off`, `local`, `remote_write`, or `remote_apply`; boolean spellings are also accepted). Disabling/weakening it changes crash-durability guarantees. |
| `max_fs_size_bytes` | Optional per-filesystem payload quota and reported capacity ceiling. `0` disables the quota. The canonical filesystem value is initialized by `mkfs.fod`; see [storage block geometry](#storage-block-geometry). This is not a physical PostgreSQL disk-usage limit. |
| `pg_visible_path` | Optional path PostgreSQL uses for the filesystem-capacity check. If omitted, FOD discovers the server data directory and checks its filesystem. |
| `copy_dedupe_enabled`, `copy_dedupe_min_blocks`, `copy_dedupe_max_blocks`, `copy_dedupe_crc_table` | Control changed-block skipping for `copy_file_range`. The feature is off by default. The minimum is a block-count gate (`0` behaves as one block); maximum `0` removes the upper cap. The optional CRC table is stored in PostgreSQL and populated on demand. With `copy_dedupe_crc_table=false` (default), FOD skips per-block CRC calculation and storage; CRC is not required for file-data integrity. |
| `lock_backend` | Selects `memory` or `postgres_lease`. PostgreSQL leases provide shared cross-host POSIX lock state on writable mounts; memory mode is process-local. Read-only mounts use memory even when postgres_lease is configured. |
| `lock_lease_ttl_seconds`, `lock_heartbeat_interval_seconds`, `lock_poll_interval_seconds` | Lease expiry, refresh cadence and wait polling cadence. All must be positive; keep heartbeat comfortably shorter than the lease TTL. |

`[database]` contains the PostgreSQL connection identity and TLS settings;
`host`/`port` are the legacy single endpoint, while role-aware endpoint lists
are documented in the example INI and in the endpoint routing sections
below. `[logging]` controls file logging with `enabled`,
`directory`, and optional `filename`; `FOD_LOG_FILE` and `FOD_LOG_DIR` are
environment overrides for the file and directory. `FOD_PROFILE` selects a
named profile when no higher-priority explicit CLI selection applies. These
sections are not `[fod]` runtime values, but follow the same
`env_first_than_ini` policy where a matching environment override exists.

`[fod-indexer]` is read by `fod-indexer` and currently supports
`skip_hidden`, `skip_components` (alias `ignore_components`), `skip_prefixes`
(alias `ignore_prefixes`), `skip_paths` (alias `ignore_paths`), and
`allow_extensions`. List values accept commas, semicolons, or newlines.
Component names skip matching path components; prefix values skip nested path
prefixes. An extension allowlist limits scan/hash/plan/materialize/clean to
those extensions. These indexer settings do not have `FOD_*` environment
overrides.

## FUSE concurrency and logical admission

### `fuse_event_threads`

Environment override: `FOD_FUSE_EVENT_THREADS`.

Number of `fuser` event-loop workers. Since FOD 3.5.21, the valid range
is `2..=256`; both the fallback and example value are `8`. Single-worker
configurations are rejected. Finite worker saturation remains possible.
Changing this setting requires a remount.

### `fuse_clone_fd`

Environment override: `FOD_FUSE_CLONE_FD`.

Boolean `fuser::Config::clone_fd` control. Both the fallback and example INI
are `false`. It is effective only with more than one FUSE event thread.
Enable it only after validating the behavior and performance on the target
kernel and FUSE stack.

### `task_read_active_limit`

Environment override: `FOD_TASK_READ_ACTIVE_LIMIT`.

Non-negative process-local logical read admission limit. `0` disables
enforcement while retaining observability. Both the fallback and example
INI use `0`.

### `task_write_active_limit`

Environment override: `FOD_TASK_WRITE_ACTIVE_LIMIT`.

Non-negative process-local logical write/copy admission limit. `0` disables
enforcement. The fallback is `0`; the example INI uses `4` with eight FUSE
event threads.

The effective positive write concurrency cannot exceed the smaller of event
threads and the admission limit.

## Additional FUSE startup controls

### `fuse_max_write_bytes`

Environment override: `FOD_FUSE_MAX_WRITE_BYTES`.

Startup-only maximum write request size requested from `fuser::KernelConfig`
during the FUSE `init` handshake. The example INI default is
`1MiB` (`1048576` bytes). The value must be positive and fit in `u32`. If
`fuser` reports a smaller supported value, FOD retries with that value and
continues mounting.

This setting does not change the FOD storage block size. A newly initialized
filesystem defaults to 32 KiB storage blocks, so a 1 MiB FUSE write request may
span 32 default FOD blocks. An existing 4 KiB filesystem would span 256 of its
persisted blocks for the same request. `512KiB` and `256KiB` remain supported as
explicit INI or `FOD_FUSE_MAX_WRITE_BYTES` overrides.

### `fuse_max_readahead_bytes`

Environment override: `FOD_FUSE_MAX_READAHEAD_BYTES`.

Startup-only maximum readahead size requested from the kernel during the FUSE
`init` handshake. The default is `512KiB`. If the kernel exposes a smaller
maximum, FOD accepts the kernel value instead of rejecting the mount. A kernel
that exposes no readahead capacity is logged with effective value `0`.

This is separate from `read_ahead_blocks` and
`sequential_read_ahead_blocks`. Those settings control FOD's internal block
prefetch policy and remain `4` and `8` by default; with the 32 KiB
new-filesystem default those correspond to 128 KiB and 256 KiB respectively,
while existing filesystems scale them using their persisted `block_size`.

`direct_io_read_prefetch_blocks` controls an additional internal prefetch
window for sequential `fopen_direct_io` reads. The default is `512` blocks,
which is a 16 MiB range on a 32 KiB filesystem and a 2 MiB range on a historical
4 KiB filesystem. This does not change the storage block format and does not
change the kernel's callback size; it reduces repeated PostgreSQL range fetches
behind direct-I/O callbacks. Set `FOD_DIRECT_IO_READ_PREFETCH_BLOCKS=0` to
reproduce the old no-prefetch diagnostic path.

The startup log reports both requested and effective limits. With the current
standard request sizes a representative line is:

```text
FOD FUSE negotiated: requested_max_write=1048576 effective_max_write=1048576 requested_max_readahead=524288 effective_max_readahead=524288 ...
```

The effective values may be lower when the host kernel/FUSE stack advertises a
smaller supported ceiling.

### `allow_other`

Environment override: `FOD_ALLOW_OTHER`. Boolean FUSE session access policy.
The example INI keeps it `false`.

### `entry_timeout_seconds`

Environment override: `FOD_ENTRY_TIMEOUT_SECONDS`. The startup configuration
accepts a finite non-negative value, but FOD 3.4.676 forces the effective FUSE
entry-cache TTL to zero. A positive configured value does not enable kernel
positive-dentry caching in this release. This prevents a cached pathname from
hiding a remote rename, unlink or replacement. Leave the key commented out or
set it to zero.

### `attr_timeout_seconds`

Environment override: `FOD_ATTR_TIMEOUT_SECONDS`. Optional non-negative FUSE
attribute-cache timeout, sent separately from entry TTLs in entry, create and
getattr replies. If unset, the runtime metadata-cache timeout is used. Kept
commented by default. The effective attribute TTL is forced to zero if any
of the following conditions holds: the mount is writable, degraded read-only,
uses `default_permissions=true`, uses `fopen_direct_io=true`, or enables
`cross_mount_strict_reads`. On writable mounts, Linux can otherwise select an
`O_APPEND` offset from a stale inode size. The configured attribute TTL is
used only on non-degraded read-only mounts with all three of those flags
disabled. The effective value appears in the startup log.

### `negative_timeout_seconds`

Environment override: `FOD_NEGATIVE_TIMEOUT_SECONDS`. The startup configuration
accepts a finite non-negative value, but FOD 3.4.676 forces the effective
negative-entry TTL to zero. A positive configured value does not enable negative
lookup caching: a cached `ENOENT` could otherwise hide a file created on another
mount. Leave the key commented out or set it to zero.

## Whole-file copy prerequisites

The PostgreSQL-coordinated `fod-copy` workflow requires all live mounts sharing the filesystem to use strict cross-mount direct I/O. Use `cross_mount_strict_reads=true` consistently for participating mounts; otherwise copy begin fails closed. The destination must have no competing open handles. While the copy is active, other handles/mounts receive `EBUSY` for content and metadata operations, and strict-mode `mmap` is unavailable. The current release uses schema 44; verify the feature requirements in your installed build. See [architecture](architecture.md#whole-file-copy-and-recovery).

## Cross-mount reads, degraded mode and hang guard

These settings are available in `[fod]` and accept matching `FOD_*` overrides.
The source precedence follows `env_first_than_ini`; see the rules at the start
of this document.

### `cross_mount_strict_reads`

Environment override: `FOD_CROSS_MOUNT_STRICT_READS`. Defaults to `false`.
When enabled, reads use the strict cross-mount coherence path, disable
cache-coherence registration and use direct I/O semantics. Keep this opt-in
unless all mounts should pay the additional coherence/read-path cost.

### `degraded_readonly_enabled`

Environment override: `FOD_DEGRADED_READONLY_ENABLED`. Defaults to `false`.
Enables degraded read-only operation only when role-aware routing and a
validated physical replica endpoint are configured. FOD rejects startup when
those prerequisites are not met.

### `fuse_hang_guard_seconds` and `fuse_hang_guard_interval_seconds`

Environment overrides: `FOD_FUSE_HANG_GUARD_SECONDS` and
`FOD_FUSE_HANG_GUARD_INTERVAL_SECONDS`. Defaults are `15` and `5` seconds.
The timeout value `0` disables the guard. The interval must be positive and is
clamped to the timeout when the timeout is enabled.


## PostgreSQL runtime controls



`pg_write_transaction_limit` and `pg_control_transaction_limit` are startup-only
process-local controls propagated to `FOD_PG_WRITE_TRANSACTION_LIMIT` and
`FOD_PG_CONTROL_TRANSACTION_LIMIT`.

- `0` disables the corresponding transaction gate.
- positive values bound concurrently active explicit PostgreSQL transactions.
- queue wait happens after connection acquisition but before `BEGIN`.
- permit lifetime ends after commit/rollback/error handling.
- write and control/lease lanes are independent.
- these controls do not replace `pool_max_connections`.

Both program fallbacks are `0`. The example INI values are `4` for write and
`2` for control/lease.

## PostgreSQL payload byte budget

`pg_payload_in_flight_limit_bytes` is propagated at startup to
`FOD_PG_PAYLOAD_IN_FLIGHT_LIMIT_BYTES` and accepts the same byte-size syntax as
other FOD size settings, for example `64MiB`.

- `0` disables the byte-admission gate.
- the budget is process-local and shared across PostgreSQL lanes;
- admission is FIFO and based on logical persist input bytes;
- the permit is acquired before the persist operation becomes active and is
  released by RAII after success or failure;
- a request larger than the limit may run only as the sole reserved payload;
- transaction limits and connection-pool limits remain independent.

The program fallback is `0`; the example INI uses `64MiB`. This is a logical
admission budget, not a hard limit on the process's total memory consumption.

## PostgreSQL endpoint startup routing

`pg_endpoint_routing_enabled` is propagated to
`FOD_PG_ENDPOINT_ROUTING_ENABLED`. The fallback is `false`; the example INI
enables it, while legacy
single-node `host` + `port` keeps existing single-DSN behavior. Enabling
endpoint routing also selects the `pg_lanes` startup path even when dedicated
pool lanes are disabled; in that case the selected endpoint is used by the
shared repository pool.

For multi-endpoint configuration:
- endpoint roles come from `primary_hosts` / `replica_hosts` or live discovery,
  never list position;
- `primary` requires a healthy writable primary;
- `replica` requires an observed healthy replica;
- `auto` prefers writable primary and otherwise may select a healthy read-only
  endpoint;
- the selected endpoint overrides only host/port in the base DSN, preserving
  database, credentials and TLS settings;
- writable mounts stay pinned to the selected primary.

## PostgreSQL runtime primary failover

`pg_runtime_failover_enabled` is propagated to
`FOD_PG_RUNTIME_FAILOVER_ENABLED`. The fallback is `false`; the example INI
sets it to `true`. Enabling this setting alone does not promote a standby,
provide cluster fencing or restore lost FUSE file descriptors.

When enabled together with multi-endpoint routing on a writable mount:
- the selected primary is target generation 1;
- replayable connection failure advances the generation and rotates to the next
  configured primary/unknown candidate;
- every newly connected target must live-probe as writable primary;
- cached connections are tagged with the generation that created them;
- cached/in-flight connections from an old generation are discarded instead of
  re-entering the pool;
- only one existing operation replay is attempted, preserving the prior replay
  safety boundary.

The setting must only be enabled for HA/proxy primary entrypoints representing
the same authoritative PostgreSQL primary/cluster. FOD does not support safe independent multi-primary operation.

## PostgreSQL replica read consistency routing

`pg_replica_read_routing_enabled` maps to
`FOD_PG_REPLICA_READ_ROUTING_ENABLED` and defaults to `false`.

When enabled on a writable multi-endpoint mount, only healthy observed replicas
enter the read target set. Replica connections are role-validated and isolated
from the primary pool. Successful primary write-lane work captures
`pg_current_wal_lsn()`. Stale-sensitive reads compare the replica replay LSN
with that barrier and fall back to primary on lag or uncertainty.

The barrier is process-local; another FOD writer does not automatically advance
it.


## PostgreSQL connection settings

The `[database]` section accepts `host`, `port`, `dbname`, `user`, and `password`. Optional TLS keys are `sslmode`, `sslrootcert`, `sslcert`, and `sslkey`. Certificate paths are resolved relative to the INI file when they are not absolute. Matching `FOD_PG_*` variables use the same `env_first_than_ini` policy. Do not store a production password in a publicly shared example file. An omitted or explicit `sslmode=disable` is not passed to libpq by FOD in this baseline; use `verify-full` explicitly for remote TLS identity verification.

Endpoint lists use `primary_hosts`, `replica_hosts`, or the transitional `hosts` key. Values are comma-separated `host:port` endpoints. Do not combine `hosts` with role-aware lists. Runtime routing must be enabled with `pg_endpoint_routing_enabled`; each endpoint is checked for its live PostgreSQL role. Runtime failover is only suitable for endpoints belonging to the same authoritative PostgreSQL cluster.

## Logging settings

`[logging] enabled` switches file logging on or off. `directory` selects its directory and optional `filename` selects a name within that directory. If `filename` is omitted, FOD derives a separate name from the INI basename. `FOD_LOG_FILE` and `FOD_LOG_DIR` are environment overrides subject to `env_first_than_ini`; `log_level` is configured in `[fod]`.

## Indexer settings

`[fod-indexer]` supports `skip_hidden`, `skip_components`, `skip_prefixes`, `skip_paths`, and `allow_extensions`. `ignore_components`, `ignore_prefixes`, and `ignore_paths` are compatibility aliases. Lists accept commas, semicolons, or newlines. Components match individual path elements; prefixes match nested paths. An extension allowlist limits scan, hash, planning, materialization, and cleanup operations. These settings are read from INI and have no corresponding `FOD_*` environment variables.
