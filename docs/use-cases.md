# When to use FOD

[Home](../README.md) · [Polski](use-cases.pl.md)

This guide describes FOD source 3.4.676 (schema 44), checked on 2026-12-07.
Published images can lag behind the source; see [installation](docker-ghcr.md)
for verified tags.

## 1. Shared files across Linux hosts

Several applications or workstations need a common collection of documents
or generated files without keeping separate copies. Each host mounts FOD
against the same authoritative PostgreSQL filesystem. PostgreSQL coordinates
namespace changes and shared ownership.

For writable mounts start with `lock_backend=postgres_lease`, preserve permission checks and use
one authoritative primary. Validate concurrency and cache behavior with
your actual applications. Read-only mount locks are local, not a distributed
writer coordination mechanism. A mount is not an offline copy.

## 2. Centralized document and application storage

A team already operating PostgreSQL can store files in a database-managed
repository while retaining familiar Linux paths. FOD stores persistent
contents and metadata in PostgreSQL. Administrators can monitor database
capacity, connections and WAL alongside FOD performance.

Start with the [example INI](../examples/fod_config.example.ini) and review
`max_fs_size_bytes`, `pool_max_connections` and write-buffer controls in
[configuration](configuration.md). Allow space for indexes, WAL and
maintenance: the FOD quota is not a physical disk limit. FOD is not itself
a document workflow, full-text search or file-version-history service.

## 3. Backup, archival and recovery

PostgreSQL backup and recovery tools can form part of a file protection
strategy because persistent data lives in the database. Back up the entire
required database state consistently, protect deployment configuration and
test restoration in isolation. Set recovery objectives appropriate for
your applications. Buffered writes are not necessarily durable until the
required synchronization and commit complete.

Keep `synchronous_commit=on` unless weaker durability is explicitly
accepted. Replication alone does not protect against accidental deletion
or corruption. FOD does not automatically provide immutable backups,
retention policies or historical file versions.

## 4. Catalogue distributed files and identify duplicates

The optional `fod-indexer` scans filesystem-backed paths, hashes content,
groups duplicate content and prepares import plans. Local disks, mounted
network shares and exported directories can be sources; the path must
already be locally accessible. Source kinds do not imply direct remote
crawlers. Review a dry-run plan before materializing into FOD. Import is
designed not to delete, move or replace source files.

Duplicate identification is content-based, not filename-based; it is not
a promise that every ordinary write is automatically deduplicated. Review
`skip_hidden`, `skip_components`, `skip_prefixes`, `skip_paths` and
`allow_extensions` before scanning. Keep separate source backups and
verify the installed build includes the indexer.

## 5. Large file copy with explicit recovery

The dedicated `fod-copy` workflow records durable progress in PostgreSQL.
After database admission, competing access to a partial destination returns
EBUSY. Source and destination must be on the same mount; a new destination
must not exist. An error before admission may leave an ordinary empty file. Resume requires
matching source identity and a valid new owner after the old owner expires.
Abandonment is an explicit checked deletion of an incomplete copy.

All live mounts of the filesystem must satisfy strict direct-I/O admission
and competing destination handles must be absent. Ordinary `cp` and
`copy_file_range` are not equivalent to this whole-copy workflow. See
[architecture and recovery examples](architecture.md#whole-file-copy-and-recovery).

## 6. PostgreSQL replication and controlled recovery

FOD can use role-aware endpoint selection and selected replica read paths
with one writable primary and physical standbys. Replication and promotion
are administered separately. Replica replay can lag; a process-local
read barrier is not a global freshness guarantee.

Use only endpoints representing the same authoritative cluster. External
fencing, promotion and recovery procedures must prevent independent
writable primaries. Do not assume old file descriptors survive remount or
that every interrupted operation is recovered automatically.

## When another filesystem may be a better fit

| Requirement | Consideration |
| --- | --- |
| Lowest local or random I/O latency | Local filesystems avoid database and network round trips. |
| Offline access and synchronization | FOD requires database connectivity for authoritative operations. |
| Shared writable mmap | Strict direct I/O rejects mmap for relevant handles; validate the application. |
| Complete POSIX compatibility | FOD does not claim complete compatibility with every operation and kernel option. |
| Automatic multi-primary or transparent HA | Database fencing and deployment recovery require separate verification. |
| Very large capacity at minimal cost | Measure database storage, WAL, maintenance, backup time and network costs. |

## A safe first evaluation

Use an isolated single-primary database and disposable files. Verify your
application's reads, writes, renames, permissions, concurrency, capacity
and restore procedure. Measure realistic latency and throughput before
adjusting cache, workers or durability. Test relevant failures before
expanding to shared or replicated deployments.

Next: [installation](docker-ghcr.md) · [configuration](configuration.md).
