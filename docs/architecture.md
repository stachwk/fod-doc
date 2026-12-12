# FOD architecture

[Home](../README.md) · [Polski](architecture.pl.md)

Applies to FOD source 3.5.12, schema 44 (2026-12-12).

## Overview

FOD exposes directories and files through a Linux filesystem mount. Applications
use ordinary filesystem operations; Linux forwards requests through FUSE to
the FOD process, which stores persistent state in PostgreSQL.

```text
application
    ↓ filesystem operations
Linux VFS and FUSE
    ↓ filesystem requests
FOD process
    ↓ transactions and queries
PostgreSQL
```

## Components

- **Linux VFS and FUSE** expose the mounted filesystem and deliver requests to
  the FOD process.
- **FOD** handles files, directories, attributes, locks, reads and writes.
- **PostgreSQL** stores metadata, file contents and shared state used to
  coordinate operations across mounts.
- **Supporting tools** initialize the database and filesystem, inspect
  configuration and health, monitor a deployment, and optionally index
  external file sources.

## Reads and writes

Writes pass from FUSE to FOD and then to PostgreSQL. FOD can buffer data and
group blocks to reduce database operations. The [configuration guide](configuration.md#buffering-and-cache-settings)
explains buffer and cache settings, their defaults, and what a value of `0`
means for each setting.

Reads also pass through FOD and PostgreSQL. Linux, FUSE and FOD can each cache
data or metadata. `fopen_direct_io`, FUSE writeback cache, read-ahead and cache
TTLs control different layers; they are not interchangeable.

### Durability and visibility

A successful write can acknowledge buffered data; it is not necessarily a
durable PostgreSQL commit. Applications requiring durability must check
synchronization errors. Keep synchronous_commit=on and PostgreSQL fsync=on
for normal local crash durability; remote durability also depends on the
replication configuration. A close, a successful write and a backup are
different guarantees.

In this release writable-mount file fsync flushes dirty state, then checks
the authoritative content generation and waits for pending kernel cache
invalidation acknowledgements. The acknowledgement wait has a 30-second
deadline (not a total fsync latency limit); a timeout returns EIO even if
data was already persisted. Read-only mount file fsync returns EROFS.
Expired cache sessions may still block this barrier until clean unmount or
explicit externally fenced recovery. Do not delete coordination records
to bypass the barrier. See [troubleshooting](troubleshooting.md).

### Data sharing and deduplication

File names and metadata are distinct from payload objects. Multiple file
references can share stored content through supported workflows. This is
not a guarantee that every ordinary write is deduplicated, or that hardlinks
and content-sharing files have identical semantics. The optional indexer
identifies duplicate content; copy deduplication is separately configured.
Measure actual database space, WAL and maintenance overhead rather than
assuming a fixed deduplication ratio.

## Multiple hosts

Multiple mounts can use the same filesystem. PostgreSQL is the shared authority
for namespace changes, lock state and other decisions that must be consistent
across hosts. Process memory and local caches may speed up one mount, but must
not determine the outcome of conflicts visible to another mount.

The deployment must expose one logical PostgreSQL write order. A primary and
standby are compatible when failover preserves one authoritative primary.
Independent writable primaries followed by conflict reconciliation are not a
suitable filesystem consistency model.

### Ownership, locks and caches

PostgreSQL coordinates destination and file write ownership with leases
and fencing tokens, and tracks open handles for deferred deletion of
unlinked files. This is separate from application POSIX locking.
Use postgres_lease for shared writable mounts; memory locks are local,
and read-only mounts use the memory backend even when postgres_lease is
configured. Do not rely on read-only mount locks to coordinate remote writers.

Namespace changes advance a database-backed generation in the mutation
transaction. Cache invalidation and acknowledgement coordinate participating
clients; a mount may detach on loss of trustworthy coordination.
Entry and negative-entry TTLs are effectively zero in this release.
Strict cross-mount reads additionally bypass kernel and FOD read caches
for relevant paths. These mechanisms do not imply instantaneous visibility
of uncommitted buffers, complete POSIX compatibility or automatic HA.

## Distinguish the different block and request sizes

- **FOD storage block** is the filesystem data unit. Newly initialized FOD
  filesystems default to 32 KiB. Existing filesystems retain the size recorded
  at initialization.
- **PostgreSQL page** is the server's database page size. It is a property of
  the PostgreSQL build and is independent of the FOD storage block.
- **Maximum FUSE write** limits one kernel request; it does not change FOD's
  on-disk data format.
- **FOD write buffer** controls how many blocks are grouped into a PostgreSQL
  write. Its byte size depends on the filesystem's stored block size.

## Whole-file copy and recovery

FOD source **3.4.676** includes a PostgreSQL-coordinated whole-file copy workflow through the `fod-copy` helper. This is separate from ordinary `copy_file_range`: it records copy progress and completion in PostgreSQL (schema **44**) and enforces the active operation across mounts.

```bash
fod-copy /mnt/fod/source.bin /mnt/fod/destination.bin
fod-copy --resume /mnt/fod/source.bin /mnt/fod/destination.bin
# Abandon a partial copy only after the previous owner is no longer live:
fod-copy --abandon /mnt/fod/source.bin /mnt/fod/destination.bin
```

Use source and destination on the same FOD mount. A new copy requires a
nonexistent destination: the helper creates an empty file exclusively
before starting the database-coordinated operation. An error before
operation admission can therefore leave an ordinary empty destination;
not every failed invocation is resumable. Inspect the state before retrying,
and never blindly remove a destination belonging to an active copy.
Abandon requires a readable source on the same mount and is destructive
to the incomplete destination; do not run it as a routine next step.

Once the operation is admitted, a destination undergoing it remains named in directory listings but is unavailable for normal reads, opens and modifications: competing operations return `EBUSY`. An interrupted copy is not considered complete. Resume requires the original source identity, a matching source fingerprint and PostgreSQL authorization; a live owner cannot be displaced merely because a single connection failed. The explicit abandon operation is subject to ownership/permissions and expiry checks and deletes the incomplete destination only when safe.

**Prerequisites:** all live mounts sharing the filesystem must use the strict cross-mount direct-I/O mode, and no competing open destination handles may exist. The strict mode avoids kernel page-cache bypasses of PostgreSQL admission; it rejects `mmap` for relevant file handles. This workflow has focused local and cross-host validation, but does **not** establish automatic PostgreSQL failover, split-brain prevention or seamless recovery of existing file descriptors. Ensure the installed `fod-copy` binary and mounted client are from a compatible release. The GHCR example image below may be older than the source version described here.

## Runtime requirements

FOD requires Linux 6.17.0 or newer, `/dev/fuse`, and the `fusermount3` helper.
The FOD binary is built with libfuse3 3.18.3; its fail-closed startup minimum is
3.18.2. The host helper is a separate requirement and must also be version
3.18.2 or newer; older distribution helpers may not support FOD mount options
such as `--auto-unmount`. Install a compatible helper side-by-side and select
it with `FUSERMOUNT_PATH` or the FOD process `PATH`; do not replace the host's
system libfuse library. PostgreSQL 9.5 is a technical minimum used by compatibility validation,
not a recommendation for new deployments. Select a PostgreSQL version supported
by the FOD release you deploy.

FOD does not claim complete compatibility with every POSIX option. Validate the
target Linux distribution, kernel and FUSE stack before deployment. See the
[Docker guide](docker-ghcr.md) for container-specific requirements.
