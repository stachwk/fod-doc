# FOD parameter reference

[Home](../README.md) · [Polski](parameters.pl.md) · [Configuration guide](configuration.md)

Source **3.5.10**, schema **44**, checked 2026-12-10; FUSE worker contract updated for 3.5.22 on 2026-12-15. Covers every active and optional key in the [example INI](../examples/fod_config.example.ini), not internal test controls. Fallback means no overriding value; example values are not universal optima. — means no explicit value; a parenthesized value after — is a commented example. Change one setting at a time and measure latency, throughput, memory, connections and durability. Plan a controlled remount for startup-only changes. Selected runtime settings also have a PostgreSQL-backed live-change mechanism; see the configuration guide.

## Value syntax and precedence

Bool: true/false, on/off, yes/no, 1/0. Nonnegative integers, seconds (fractional where allowed), sizes in bytes or KiB/MiB/GiB/TiB (1024) or KB/MB/GB/TB (1000). Sizes must be integral. FOD block counts depend on persisted geometry: 128 × 32 KiB = 4 MiB, but 128 × 4 KiB = 512 KiB. Distinguish FOD blocks, PostgreSQL pages and FUSE request sizes.

Precedence: explicit CLI for supported startup options; then environment or INI according to env_first_than_ini; profile overrides base [fod]. FOD_ENV_FIRST_THAN_INI overrides the precedence switch itself. Check resolved configuration and negotiated FUSE startup logs before measuring. See [configuration](configuration.md).

## [database]

### `host`

**Fallback:** `127.0.0.1` · **Example:** `127.0.0.1` · **Range / type:** hostname / IP · **ENV:** `FOD_PG_HOST`

Database address for a single endpoint. In containers use the database service name, not localhost unless PostgreSQL shares the network namespace.

### `port`

**Fallback:** `5432` · **Example:** `5432` · **Range / type:** 1–65535 · **ENV:** `FOD_PG_PORT`

TCP port of the single endpoint. Match the actual server or proxy port.

### `primary_hosts`

**Fallback:** `—` · **Example:** `— (127.0.0.1:15432,127.0.0.1:15433)` · **Range / type:** host:port, … · **ENV:** `FOD_PG_PRIMARY_HOSTS`

Candidates declared primary; live role probes still decide eligibility. Use only one authoritative cluster.

### `replica_hosts`

**Fallback:** `—` · **Example:** `— (127.0.0.1:15442,127.0.0.1:15443)` · **Range / type:** host:port, … · **ENV:** `FOD_PG_REPLICA_HOSTS`

Candidates declared replica. Replay may lag; listing an address does not promote or validate it.

### `hosts`

**Fallback:** `—` · **Example:** `— (127.0.0.1:15432,127.0.0.1:15442)` · **Range / type:** host:port, … · **ENV:** `FOD_PG_HOSTS`

Transitional unclassified endpoint list; FOD discovers live roles. Do not mix with role-specific lists.

### `dbname`

**Fallback:** `foddbname` · **Example:** `foddbname` · **Range / type:** database name / nazwa bazy · **ENV:** `FOD_PG_DBNAME`

Selects the filesystem database. A different name can select a different filesystem; verify before initialization.

### `user`

**Fallback:** `foduser` · **Example:** `foduser` · **Range / type:** role name / nazwa roli · **ENV:** `FOD_PG_USER`

PostgreSQL login role, separate from Linux UID/GID. Grant only required privileges.

### `password`

**Fallback:** `—` · **Example:** `change-me` · **Range / type:** secret / sekret · **ENV:** `FOD_PG_PASSWORD`

Database password; change the placeholder, protect the INI and avoid printing the resolved secret.

### `sslmode`

**Fallback:** `omit / pomijany` · **Example:** `— (verify-full)` · **Range / type:** disable, allow, prefer, require, verify-ca, verify-full (libpq) · **ENV:** `FOD_PG_SSLMODE`

TLS policy passed to libpq when nonempty and not disable. Both omission and the explicit value `disable` omit the connection parameter in this release; neither forces plaintext. libpq environment/default settings may apply. Prefer verify-full with trusted CA and matching hostname for remote connections.

### `sslrootcert`

**Fallback:** `—` · **Example:** `— (/path/to/ca.crt)` · **Range / type:** path / ścieżka · **ENV:** `FOD_PG_SSLROOTCERT`

Trusted CA certificate for server verification. Relative paths resolve against the INI directory.

### `sslcert`

**Fallback:** `—` · **Example:** `— (/etc/fod/.fod/tls/client.crt)` · **Range / type:** path / ścieżka · **ENV:** `FOD_PG_SSLCERT`

Client certificate for deployments requiring certificate authentication; use with sslkey.

### `sslkey`

**Fallback:** `—` · **Example:** `— (/etc/fod/.fod/tls/client.key)` · **Range / type:** path / ścieżka · **ENV:** `FOD_PG_SSLKEY`

Client private key. Restrict file access; never publish the key.

## [logging]

### `enabled`

**Fallback:** `false without section / true with section` · **Example:** `true` · **Range / type:** bool · **ENV:** `—`

Enables file logging. A missing logging section disables file logging unless environment paths enable it; this does not disable all console logs.

### `directory`

**Fallback:** `/var/log/fod` · **Example:** `/var/log/fod` · **Range / type:** absolute path / ścieżka bezwzględna · **ENV:** `FOD_LOG_DIR`

Directory for log files. Ensure write access and disk capacity; FOD_LOG_DIR may override it.

### `filename`

**Fallback:** `INI stem + .log` · **Example:** `— (db-primary.log)` · **Range / type:** single filename / nazwa pliku · **ENV:** `FOD_LOG_FILE`

Separate log filename, not a path. FOD_LOG_FILE can select an absolute file subject to precedence. Separate mounts' logs and arrange rotation.

## [fod]

### `profile`

**Fallback:** `—` · **Example:** `— (bulk_write)` · **Range / type:** named section / nazwa sekcji · **ENV:** `FOD_PROFILE`

Selects [fod.profile.NAME] overrides. CLI --profile takes precedence. A profile is a set of overrides, not a predefined performance guarantee.

### `env_first_than_ini`

**Fallback:** `true` · **Example:** `true` · **Range / type:** bool · **ENV:** `FOD_ENV_FIRST_THAN_INI`

True gives matching environment variables priority; false prefers explicit INI keys but still accepts environment values for absent keys. CLI startup overrides remain highest.

### `role`

**Fallback:** `auto` · **Example:** `auto` · **Range / type:** auto, primary, replica · **ENV:** `FOD_ROLE`

Auto prefers a writable primary; primary requires writable primary, replica selects read-only replica subject to admission. Not a promotion command.

### `force_read_only`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_RUST_FUSE_READONLY`

Forces read-only mount even on a writable database. Does not bypass role, lease or schema checks.

### `selinux`

**Fallback:** `off` · **Example:** `off` · **Range / type:** bool, auto · **ENV:** `FOD_SELINUX`

Controls SELinux integration; auto selects automatic detection. Validate host policy and FUSE capabilities before enabling.

### `acl`

**Fallback:** `off` · **Example:** `off` · **Range / type:** bool · **ENV:** `FOD_ACL`

Controls ACL support. Enable only with appropriate host capabilities and verified ACL behavior; not a replacement for POSIX permissions.

### `atime_policy`

**Fallback:** `default` · **Example:** `default` · **Range / type:** default, noatime, nodiratime, relatime, strictatime · **ENV:** `FOD_ATIME_POLICY`

Access-time policy. noatime reduces metadata writes; nodiratime suppresses directory access-time updates; relatime limits updates; strictatime requests normal access-time updates. Default leaves normal policy.

### `default_permissions`

**Fallback:** `true` · **Example:** `true` · **Range / type:** bool · **ENV:** `FOD_DEFAULT_PERMISSIONS`

Kernel checks Unix permissions in addition to FOD authorization. Keep enabled; it also forces effective FUSE attribute TTL to zero.

### `lazytime`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_LAZYTIME`

Requests Linux lazy timestamp updates; may reduce metadata traffic but changes timing of timestamp persistence. Validate on target FUSE stack.

### `sync`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_SYNC`

Requests synchronous mount behavior. Can increase write latency; not a substitute for PostgreSQL durability and application fsync.

### `dirsync`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_DIRSYNC`

Requests synchronous directory updates. May increase namespace-operation latency; validate effective behavior.

### `log_level`

**Fallback:** `info` · **Example:** `info` · **Range / type:** off, error, warn, info, debug, trace · **ENV:** `FOD_LOG_LEVEL`

Controls message verbosity, not destination. Debug/trace can increase CPU, disk use and exposure of operational details; use temporarily.

### `use_fuse_context`

**Fallback:** `true` · **Example:** `true` · **Range / type:** bool · **ENV:** `FOD_USE_FUSE_CONTEXT`

Uses FUSE request identity (UID/GID) for authorization. Keep true for ordinary multi-user operation.

### `use_rust_fuse`

**Fallback:** `true` · **Example:** `true` · **Range / type:** bool · **ENV:** `FOD_USE_RUST_FUSE`

Selects the supported Rust FUSE frontend. Do not assume false selects an available production alternative.

### `fuse_event_threads`

**Fallback:** `8` · **Example:** `8` · **Range / type:** 2–256 · **ENV:** `FOD_FUSE_EVENT_THREADS`

Callback worker count. Since 3.5.21, one worker is rejected. Finite worker saturation remains possible. More threads may improve concurrency but increase contention and resource use. Coordinate with logical task limits and pool size; restart mount.

### `fuse_clone_fd`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_FUSE_CLONE_FD`

Clones FUSE device descriptors for workers when multiple event threads are used. Benchmark before enabling; no effect with one worker.

### `fuse_max_write_bytes`

**Fallback:** `1MiB` · **Example:** `1MiB` · **Range / type:** 1–4294967295 B · **ENV:** `FOD_FUSE_MAX_WRITE_BYTES`

Requested maximum kernel write request, negotiated down if necessary. Larger requests may reduce callback overhead but increase per-request buffers. Not the storage block size.

### `fuse_max_readahead_bytes`

**Fallback:** `512KiB` · **Example:** `512KiB` · **Range / type:** 1–4294967295 B · **ENV:** `FOD_FUSE_MAX_READAHEAD_BYTES`

Requested kernel readahead cap. Larger may help sequential reads but waste work on random access. Effective zero is possible if kernel offers no readahead. Independent of FOD prefetch.

### `task_read_active_limit`

**Fallback:** `0` · **Example:** `0` · **Range / type:** integer ≥0 · **ENV:** `FOD_TASK_READ_ACTIVE_LIMIT`

Process-local logical read admission. Positive values queue excess work; lower limits reduce pressure at cost of concurrency. Zero disables this gate, not reading.

### `task_write_active_limit`

**Fallback:** `0` · **Example:** `4` · **Range / type:** integer ≥0 · **ENV:** `FOD_TASK_WRITE_ACTIVE_LIMIT`

Logical write/copy admission, independent of PG transaction gates. Positive values bound concurrency; zero disables gate. Balance with event threads.

### `pg_write_transaction_limit`

**Fallback:** `0` · **Example:** `4` · **Range / type:** integer ≥0 · **ENV:** `FOD_PG_WRITE_TRANSACTION_LIMIT`

Maximum active explicit write transactions per process. Lower values queue work before BEGIN, higher values increase database pressure. Zero disables gate.

### `pg_control_transaction_limit`

**Fallback:** `0` · **Example:** `2` · **Range / type:** integer ≥0 · **ENV:** `FOD_PG_CONTROL_TRANSACTION_LIMIT`

Independent admission limit for control/lease transactions. Too low may delay control work; too high increases concurrent database work. Zero disables gate.

### `pg_payload_in_flight_limit_bytes`

**Fallback:** `0` · **Example:** `64MiB` · **Range / type:** size ≥0 · **ENV:** `FOD_PG_PAYLOAD_IN_FLIGHT_LIMIT_BYTES`

Logical payload admission budget per process, not RSS limit. Larger permits more in-flight payload; smaller queues earlier. Oversized request admitted alone; zero disables budget.

### `pg_endpoint_routing_enabled`

**Fallback:** `false` · **Example:** `true` · **Range / type:** bool · **ENV:** `FOD_PG_ENDPOINT_ROUTING_ENABLED`

Enables role-aware routing; single host/port retains legacy path. Use with endpoint lists. Does not create replication.

### `pg_runtime_failover_enabled`

**Fallback:** `false` · **Example:** `true` · **Range / type:** bool · **ENV:** `FOD_PG_RUNTIME_FAILOVER_ENABLED`

Allows bounded replayable primary-target retry with routing. Requires same authoritative cluster, external fencing and role probes. No automatic promotion or FD recovery.

### `pg_replica_read_routing_enabled`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_PG_REPLICA_READ_ROUTING_ENABLED`

Routes eligible reads to healthy replicas, checking replay LSN against process-local barrier. Falls back on lag/uncertainty; not global freshness.

### `allow_other`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_ALLOW_OTHER`

Allows other local users to access the mount, subject to FUSE/host policy and filesystem permissions. Review access before enabling.

### `selinux_context`

**Fallback:** `—` · **Example:** `— ()` · **Range / type:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_CONTEXT`

Mount-wide label override. Host policy and kernel decide acceptance; leave unset unless required.

### `selinux_fscontext`

**Fallback:** `—` · **Example:** `— ()` · **Range / type:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_FSCONTEXT`

Filesystem security context override. Host policy and kernel decide acceptance; leave unset unless required.

### `selinux_defcontext`

**Fallback:** `—` · **Example:** `— ()` · **Range / type:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_DEFCONTEXT`

Default security context for otherwise unlabeled objects. Host policy and kernel decide acceptance; leave unset unless required.

### `selinux_rootcontext`

**Fallback:** `—` · **Example:** `— ()` · **Range / type:** SELinux context / kontekst · **ENV:** `FOD_SELINUX_ROOTCONTEXT`

Root inode security context. Host policy and kernel decide acceptance; leave unset unless required.

### `entry_timeout_seconds`

**Fallback:** `effective 0` · **Example:** `— (0)` · **Range / type:** seconds ≥0 · **ENV:** `FOD_ENTRY_TIMEOUT_SECONDS`

Accepted at startup but effective positive-entry TTL forced to zero in this release. Increasing it cannot enable cached pathnames.

### `attr_timeout_seconds`

**Fallback:** `metadata_cache_ttl_seconds` · **Example:** `— (1)` · **Range / type:** seconds ≥0 · **ENV:** `FOD_ATTR_TIMEOUT_SECONDS`

Requested kernel attribute TTL. Effective zero on writable or degraded read-only mounts or with default_permissions, fopen_direct_io or cross_mount_strict_reads. Otherwise longer TTL reduces queries but may show older attributes.

### `negative_timeout_seconds`

**Fallback:** `effective 0` · **Example:** `— (0)` · **Range / type:** seconds ≥0 · **ENV:** `FOD_NEGATIVE_TIMEOUT_SECONDS`

Accepted at startup but negative-entry TTL forced to zero. Increasing it cannot cache ENOENT.

### `pool_max_connections`

**Fallback:** `10` · **Example:** `10` · **Range / type:** integer >0 · **ENV:** `FOD_POOL_MAX_CONNECTIONS`

Connection pool limit. More connections may improve parallelism but consume PostgreSQL slots/memory. Count all mounts and other clients; admission limits are separate.

### `synchronous_commit`

**Fallback:** `on` · **Example:** `on` · **Range / type:** on, off, local, remote_write, remote_apply, true, false · **ENV:** `FOD_SYNCHRONOUS_COMMIT`

PostgreSQL commit acknowledgment policy. On preserves normal durability; off can lose acknowledged transactions on crash, local does not wait for standby, remote_write waits for remote OS write, remote_apply for replay when synchronous standbys are configured. Do not weaken without explicit recovery requirements.

### `write_flush_threshold_bytes`

**Fallback:** `0` · **Example:** `67108864` · **Range / type:** size ≥0 · **ENV:** `FOD_WRITE_FLUSH_THRESHOLD_BYTES`

Automatic dirty-buffer flush threshold. Larger may amortize database calls but increase pending data/memory; smaller flushes sooner. Zero disables threshold trigger only, not normal fsync/close. Not a hard memory cap.

### `max_fs_size_bytes`

**Fallback:** `unset runtime / database canonical` · **Example:** `10GiB` · **Range / type:** size ≥0 · **ENV:** `FOD_MAX_FS_SIZE_BYTES`

Persisted payload quota and statfs ceiling, enforced transactionally in PostgreSQL. Zero canonical value disables quota. Changing a client INI alone is not a quota migration; verify administrative procedure. Not physical disk use.

### `pg_visible_path`

**Fallback:** `—` · **Example:** `— (/var/lib/postgresql/data/pgdata)` · **Range / type:** path / ścieżka · **ENV:** `FOD_PG_VISIBLE_PATH`

Overrides path for capacity checks; must be visible to the process performing statvfs and correspond to the intended storage. Wrong path can report wrong capacity or EIO.

### `read_cache_blocks`

**Fallback:** `1024` · **Example:** `1024` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_READ_CACHE_BLOCKS`

Process-local data cache capacity. 1024 × 32 KiB = 32 MiB logical payload, plus overhead. Larger can improve repeated reads; smaller saves memory. Zero disables this cache, not kernel cache.

### `recent_write_cache_max_bytes`

**Fallback:** `unset: max(16 × read_cache_blocks, 256) blocks` · **Example:** `64MiB` · **Range / type:** size ≥0 bytes · **ENV:** `FOD_RECENT_WRITE_CACHE_MAX_BYTES`

Caps retained `Vec` payload capacity in the process-local recent-write cache after trimming. The fallback retains the legacy entry-count policy, capped by the file's block count. Zero disables this cache while leaving the ordinary read cache controlled by `read_cache_blocks`; `read_cache_blocks=0` disables both. A changed value applied through runtime reload clears the recent-write cache. This is not a process RSS limit: new payloads can temporarily exceed it, active readers can retain evicted payloads, and map/allocator overhead is additional.

### `read_cache_eviction_policy`

**Fallback:** `fifo` · **Example:** `fifo` · **Range / type:** fifo, lru · **ENV:** `FOD_READ_CACHE_EVICTION_POLICY`

FIFO evicts oldest inserted blocks; LRU evicts least recently used. LRU may help repeated hot blocks but adds tracking. No effect with cache disabled.

### `read_ahead_blocks`

**Fallback:** `4` · **Example:** `4` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_READ_AHEAD_BLOCKS`

General FOD prefetch window. Larger can reduce future round trips but read unused data; zero disables this window.

### `sequential_read_ahead_blocks`

**Fallback:** `8` · **Example:** `8` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_SEQUENTIAL_READ_AHEAD_BLOCKS`

Sequential prefetch window. Larger favors sequential streams but uses bandwidth/memory; zero disables this window.

### `direct_io_read_prefetch_blocks`

**Fallback:** `512` · **Example:** `512` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_DIRECT_IO_READ_PREFETCH_BLOCKS`

Additional sequential direct-I/O prefetch. 512 blocks = 16 MiB at 32 KiB. Larger may reduce round trips; zero disables extra prefetch, not direct I/O.

### `small_file_read_threshold_blocks`

**Fallback:** `8` · **Example:** `8` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_SMALL_FILE_READ_THRESHOLD_BLOCKS`

Whole-file read optimization up to threshold. Larger may speed small files but overfetch partial reads; zero disables optimization.

### `workers_read`

**Fallback:** `4` · **Example:** `4` · **Range / type:** integer ≥0 · **ENV:** `FOD_WORKERS_READ`

Read worker parallelism. More may help large spans but increase CPU/connections; zero accepted, do not interpret as disabling reads. Tune with minimum threshold.

### `workers_read_min_blocks`

**Fallback:** `8` · **Example:** `8` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_WORKERS_READ_MIN_BLOCKS`

Minimum span for read worker path. Lower makes more operations eligible for parallelism; higher avoids overhead for small reads. Zero accepted.

### `workers_write`

**Fallback:** `4` · **Example:** `4` · **Range / type:** integer ≥0 · **ENV:** `FOD_WORKERS_WRITE`

Write worker parallelism. More may help large writes but increase memory and database pressure; zero accepted, not disabling writes. Tune with write threshold and admission.

### `workers_write_min_blocks`

**Fallback:** `8` · **Example:** `8` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_WORKERS_WRITE_MIN_BLOCKS`

Minimum span for write worker path. Lower enables worker path for smaller spans; higher reduces overhead for small writes. Zero accepted.

### `persist_buffer_chunk_blocks`

**Fallback:** `128` · **Example:** `128` · **Range / type:** integer >0 blocks · **ENV:** `FOD_PERSIST_BUFFER_CHUNK_BLOCKS`

Blocks per PostgreSQL persist batch. 128 × 32 KiB = 4 MiB logical payload. Larger may reduce batch overhead but increase per-batch memory/latency; smaller reverses tradeoff. Zero invalid; not FUSE request size.

### `persist_block_transport`

**Fallback:** `copy_binary_staging` · **Example:** `copy_binary_staging` · **Range / type:** copy_binary_staging, binary_bytea, legacy_hex · **ENV:** `FOD_PERSIST_BLOCK_TRANSPORT`

Selects payload transport: binary COPY staging, binary bytea or compatibility hex encoding. Keep default unless controlled compatibility/performance tests justify change.

### `data_object_swap_cleanup`

**Fallback:** `immediate` · **Example:** `immediate` · **Range / type:** immediate, deferred · **ENV:** `FOD_DATA_OBJECT_SWAP_CLEANUP`

Immediate removes obsolete object rows within overwrite transaction; deferred leaves unreferenced objects for explicit GC. Deferred may shift latency but requires maintenance and space monitoring.

### `fopen_direct_io`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_FOPEN_DIRECT_IO`

Bypasses kernel page cache on FOD file opens. May reduce cache-coherence risk but increase repeated-read cost and affect mmap. Does not disable FOD's internal prefetch or enable the full strict cross-mount contract.

### `fuse_writeback_cache`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_FUSE_WRITEBACK_CACHE`

Allows negotiated kernel writeback buffering. Can combine writes but changes when FOD sees them; validate multi-mount behavior and durability. False does not disable FOD's own write buffer.

### `cross_mount_strict_reads`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_CROSS_MOUNT_STRICT_READS`

Strict cross-mount direct-I/O mode, bypasses cache-coherence registration and uses authoritative read admission. Required for whole-file copy on all live mounts; rejects relevant mmap and forces attribute TTL zero. May increase DB work.

### `degraded_readonly_enabled`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_DEGRADED_READONLY_ENABLED`

Opt-in degraded read-only path requiring role-aware routing and validated physical replica. Not a transparent HA guarantee or permission to write to standby.

### `fuse_hang_guard_seconds`

**Fallback:** `15` · **Example:** `15` · **Range / type:** integer ≥0 seconds · **ENV:** `FOD_FUSE_HANG_GUARD_SECONDS`

Hang guard timeout. Lower detects unresponsive mounts sooner but may react to temporary stalls; higher delays detection. Zero disables guard. Not a transaction timeout.

### `fuse_hang_guard_interval_seconds`

**Fallback:** `5` · **Example:** `5` · **Range / type:** integer >0 seconds · **ENV:** `FOD_FUSE_HANG_GUARD_INTERVAL_SECONDS`

Guard probe cadence, clamped to enabled timeout. Smaller probes more often, larger delays observation. Zero invalid.

### `copy_dedupe_enabled`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_COPY_DEDUPE_ENABLED`

Enables changed-block skipping for ordinary copy_file_range when eligible. May save writes for matching content but adds comparison work; not automatic global deduplication.

### `copy_dedupe_min_blocks`

**Fallback:** `0` · **Example:** `16` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_COPY_DEDUPE_MIN_BLOCKS`

Minimum block span for copy dedupe; zero behaves as one. Higher excludes smaller copies, lower increases opportunities and comparison overhead.

### `copy_dedupe_max_blocks`

**Fallback:** `0` · **Example:** `0` · **Range / type:** integer ≥0 blocks · **ENV:** `FOD_COPY_DEDUPE_MAX_BLOCKS`

Upper size gate for copy dedupe. Zero means no upper cap; positive cap excludes larger spans. Use with minimum and enabled flag.

### `copy_dedupe_crc_table`

**Fallback:** `false` · **Example:** `false` · **Range / type:** bool · **ENV:** `FOD_COPY_DEDUPE_CRC_TABLE`

Optional PostgreSQL CRC table for copy dedupe. True adds CRC calculation/storage maintenance; false skips it. Not required for file payload integrity.

### `metadata_cache_ttl_seconds`

**Fallback:** `1` · **Example:** `1` · **Range / type:** seconds ≥0 · **ENV:** `FOD_METADATA_CACHE_TTL_SECONDS`

FOD metadata cache lifetime. Longer reduces repeated queries but may retain older metadata subject to coherence rules; zero disables cache. Distinct from kernel entry/attribute TTL.

### `statfs_cache_ttl_seconds`

**Fallback:** `2` · **Example:** `2` · **Range / type:** seconds ≥0 · **ENV:** `FOD_STATFS_CACHE_TTL_SECONDS`

Cache lifetime for capacity statistics (df). Longer reduces accounting queries but may report older free space. Zero disables cache; does not weaken transactional quota enforcement.

### `lock_backend`

**Fallback:** `postgres_lease` · **Example:** `postgres_lease` · **Range / type:** memory, postgres_lease · **ENV:** `FOD_LOCK_BACKEND`

POSIX lock backend. PostgreSQL leases share lock state across hosts; memory is local only. Keep postgres_lease for shared writable mounts. Read-only mounts use memory regardless of this setting; this is not a switch for all ownership mechanisms.

### `lock_lease_ttl_seconds`

**Fallback:** `30` · **Example:** `30` · **Range / type:** seconds >0 · **ENV:** `FOD_LOCK_LEASE_TTL_SECONDS`

Lock lease expiry. Longer tolerates longer interruptions but delays expiry; shorter increases expiry risk. Keep heartbeat comfortably below TTL; not a replacement for cluster fencing.

### `lock_heartbeat_interval_seconds`

**Fallback:** `10` · **Example:** `10` · **Range / type:** seconds >0 · **ENV:** `FOD_LOCK_HEARTBEAT_INTERVAL_SECONDS`

Lock lease renewal cadence. Shorter increases database traffic but gives more renewal opportunities; longer risks expiry. Keep comfortably below TTL.

### `lock_poll_interval_seconds`

**Fallback:** `0.05` · **Example:** `0.1` · **Range / type:** seconds >0 · **ENV:** `FOD_LOCK_POLL_INTERVAL_SECONDS`

Polling interval for waiting on locks. Smaller may reduce wait latency but increases queries; larger reduces polling load and may delay acquisition.

## [fod-indexer]

### `skip_hidden`

**Fallback:** `true` · **Example:** `true` · **Range / type:** bool · **ENV:** `—`

Skip dotfiles and dot-directories. False includes hidden sources; review privacy and scope before scanning.

### `skip_components`

**Fallback:** `empty / pusta` · **Example:** `cache,caches,build,dist,node_modules,target,tmp,temp,out,__pycache__` · **Range / type:** list / lista · **ENV:** `—`

Exclude exact path components (case normalized). Larger lists reduce scanning scope. Alias ignore_components.

### `skip_prefixes`

**Fallback:** `empty / pusta` · **Example:** `— (Android/data/com.example/cache,work/tmp)` · **Range / type:** list / lista · **ENV:** `—`

Exclude nested relative path prefixes; separators normalized. Alias ignore_prefixes. Review scope before cleanup or import.

### `skip_paths`

**Fallback:** `empty / pusta` · **Example:** `— (.venv,node_modules,work/cache)` · **Range / type:** list / lista · **ENV:** `—`

Convenience list of components or prefixes; entries containing slash/backslash are prefixes. Adds to other exclusions. Alias ignore_paths.

### `allow_extensions`

**Fallback:** `unset / brak` · **Example:** `— (txt,pdf,jpg,jpeg,png,gif,webp,heic,doc,docx,xls,xlsx,ppt,pptx,csv,odt,ods,odp,gdoc,gsheet,gslides)` · **Range / type:** list / lista · **ENV:** `—`

Allowlist extensions, case-normalized, leading dot optional. Empty list means unrestricted; nonempty excludes files without matching extension including extensionless files. Applies to scan/hash/plan/materialize/clean.

## Geometry and safety

`block_size` is not a normal runtime key: new filesystems default to 32768 bytes, persisted in PostgreSQL at initialization. Changing existing geometry requires a format migration. Do not configure independent writable primaries, disable permission checks for performance, or confuse replication with backup. See [architecture](architecture.md) and [installation](docker-ghcr.md).
