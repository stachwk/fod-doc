# What can FOD be used for?

[Home](../README.md) · [Polski](use-cases.pl.md) · [Linux installation](linux-installation.md) · [Architecture](architecture.md)

Applies to FOD 3.5.22, schema 44, released on 2026-12-15. These are possible
uses of existing FOD mechanisms, not a list of certified applications or
performance guarantees. Verify host requirements, application compatibility
and license terms before deployment.

## How does FOD differ from a conventional disk?

FOD (Filesystem On DataBaseEngine) uses PostgreSQL as a file storage engine.
A Linux application sees a mounted directory: it can read and write files,
create directories and perform supported namespace and metadata operations
without implementing SQL-based file storage itself.

The distinguishing design is that durable contents, metadata and shared
operation coordination reside in PostgreSQL. Instead of maintaining
independent local copies on several computers, clients can mount one
logical filesystem. Application hosts and the database server can be
administered separately.

```text
Workstation A (Linux) ---- FOD / FUSE ---+
Server B      (Linux) ---- FOD / FUSE ---+--> PostgreSQL primary
Server C      (Linux) ---- FOD / FUSE ---+          |
                                                   +--> standby (optional)
                                                   +--> backups and WAL
```

Clients need access to the intended cluster, not its physical data
directory. Backups and standbys require separate administrator setup.
PostgreSQL coordinates conflicts across mounts; local buffering and caches
still affect visibility before synchronization. This does not turn an
arbitrary sequence of application operations on multiple files into a
single atomic transaction.

## 1. Shared files across Linux hosts

**Problem:** multiple computers need the same documents, reports or
generated files. Independent local copies require manual reconciliation.

**Use:** mount the same FOD filesystem on each computer. Applications use
ordinary paths and supported filesystem permissions. PostgreSQL coordinates
namespace conflicts and write ownership.

**Example:** a workstation places input in `/mnt/fod/input`, a processing
server writes output in `/mnt/fod/results`, and another workstation reads
finished results. Applications should agree on how completed files are
published.

**Benefit:** a common resource rather than independent copies and
synchronization scripts. Moving work to another computer need not require
transferring the entire filesystem.

Use one authoritative primary and `lock_backend=postgres_lease` for
writable shared mounts. Validate permissions, UID/GID, cache behavior,
visibility after fsync and application handling of conflicts such as EBUSY.
Read-only mount locks are local. A mount is not an offline copy.

## 2. Centralized documents, photos and application files

**Problem:** data lives in directories scattered across services and
computers, complicating responsibility for storage and recovery.

**Use:** maintain a PostgreSQL-managed collection of PDFs, scans, photos,
CSV/JSON exports, project files and other content for which centralized
management matters more than minimal local I/O latency. Organize collections
into directories and apply supported Linux permissions.

**Example:** a home archive of documents, photos from several devices or
completed projects, accessible from multiple computers. The administrator
monitors PostgreSQL capacity and organizes backup and recovery through a
common procedure.

FOD is not itself a photo gallery, document workflow system, full-text
search service or file-version-history product. A separate application
can provide those functions after compatibility testing. Do not assume
isolation of untrusted users with direct SQL access to the database.

## 3. Automation and data-processing outputs

**Problem:** jobs launched by cron, systemd or other automation tools on
several servers create reports and output files in separate locations.

**Use:** shared FOD directories can hold inputs and completed outputs.
Tools that work with ordinary Linux paths can use the mount without
implementing a dedicated SQL file client.

**Example:** a job obtains data, writes a temporary file, synchronizes it
as required by its durability policy and publishes a finished file under
an agreed name. Another host consumes only results that the application
has designated complete. If mount readiness cannot be established, the job
must not write into the underlying directory.

**Benefit:** execution hosts are separated from durable output storage.
FOD does not provide a job queue, scheduler, ETL protocol or exactly-once
processing guarantee. Applications own retry, completion and consistency
rules between their own databases and files.

## 4. Laboratories, technical projects and research datasets

**Problem:** several hosts run experiments, but inputs, configurations,
logs and results must remain accessible after a compute host finishes.

**Use:** FOD can hold shared durable datasets and outputs from analysis,
benchmarks, simulations or media processing. Keep experiments in separate
directories; external tools record software versions, settings and hashes
alongside results. Recover earlier database state into an isolated cluster
when appropriate.

**Benefit:** a durable collection independent of an individual compute
host's disk, with ordinary file access from other hosts.

Evaluate very intensive temporary/scratch I/O on local SSD first. FOD
does not guarantee local NVMe performance or provide an experiment
reproducibility platform by itself.

## 5. Catalogue distributed files and identify duplicates

**Problem:** photographs, documents and archives are scattered across disks,
NAS, SMB shares and device exports. Identical names do not prove identical
content.

**Use:** the `fod-indexer` tool included in released packages registers
sources, scans filesystem paths, hashes content, groups duplicate content
and prepares import plans. Sources must be locally accessible paths;
current source kinds do not implement direct remote crawlers. Mount an SMB
share or expose phone/repository files through an appropriate export first.

A practical workflow:

1. Register each disk, mounted share or export directory separately.
2. Scan and hash sources; review read failures and changed files.
3. Review duplicate groups and a dry-run import plan.
4. Materialize selected data only after reviewing the plan and capacity.
5. Verify file counts, paths and hashes; retain source backups.

Import is designed not to delete, move or replace source files. Duplicate
identification is content-based, not filename-based. Ordinary writes through
the mount do not guarantee global deduplication; supported content-sharing
mechanisms have their own conditions.

**Example:** consolidate several copies of family photographs or project
archives without erasing original disks. Review `skip_hidden`,
`skip_components`, `skip_prefixes`, `skip_paths` and `allow_extensions`
before scanning. Source names must meet UTF-8 requirements.
Catalogue metadata alone is not a backup of external source contents.

## 6. Integrate the catalogue with search, OCR and AI tools

A separate application may need a common source catalogue, stable file IDs,
paths, sizes and content hashes rather than scanning every storage device
itself.

Through `fod-indexer`, FOD offers versioned JSON responses, metadata
search and source reads with revalidation. Example commands for a
configured catalogue:

```bash
fod-indexer --output json capabilities
fod-indexer --output json file list --limit 100
fod-indexer --output json file search report --extension pdf
```

Consumers should inspect the API version, pagination and consistency
contract. A live catalogue can change, and underlying source files may
change or disappear; handle explicit read errors.

**Benefit:** a common catalogue and provenance can support separate text
extraction, OCR, classification or AI analysis tools. FOD itself does not
perform OCR, generate embeddings, recognize images or provide semantic
search. External applications implement these functions and their own
content and metadata access controls.

## 7. Backup, archival and file recovery

**Problem:** application data and file backups may be managed by separate
tools, on different hosts and schedules.

**Use:** persistent FOD data resides in PostgreSQL, so administrators can
use established database mechanisms: logical backup, physical base backup
and WAL archiving with point-in-time recovery (PITR).

**Example:** after accidental changes to a document collection, restore
the database into an isolated cluster. After validation, export the
required recovered documents to a safe location without automatically
replacing the active production database.

**Benefit:** reuse database backup infrastructure and DBA procedures for
stored files. Protect the entire required database state, roles, privileges,
metadata relationships, FOD configuration and required external sources.
A backup covers committed state, not dirty client buffers. Define RPO/RTO;
for planned application-consistent recovery points stop writes and confirm
synchronization.

FOD is not an automatic backup service and does not inherently provide
immutable copies, retention, encryption or per-file version history.
Replication can propagate accidental deletion too.
See [backup and recovery](backup-recovery.md).

## 8. Large files and controlled copy recovery

**Problem:** after a copying process fails, another application might
mistake a partial destination for a completed file.

**Use:** the dedicated whole-file copy workflow records progress in
PostgreSQL. After admission, competing operations on the partial destination
receive EBUSY while its name remains visible. Once valid ownership and
source identity are established, the operation can explicitly resume from
committed progress or be safely abandoned.

This is the dedicated `fod-copy` workflow, not ordinary cp or
copy_file_range. The standard 3.5.22 DEB/RPM/client image payload does not
declare a separate fod-copy executable; verify access to a compatible
helper before planning deployment. Source and destination must be on the
same mount, a new destination must not exist, and all live mounts must
meet strict direct-I/O admission requirements. Competing destination
handles are not allowed. Not every pre-admission failure is resumable.

This is useful for controlled large-file copying within FOD, not generic
automatic network transfer resumption. See
[whole-file copy and recovery](architecture.md#whole-file-copy-and-recovery).

## 9. PostgreSQL replication and resilient infrastructure

**Problem:** failure of a storage server can stop several applications
that depend on the same files.

**Use:** FOD can operate with one writable PostgreSQL primary and its
physical standbys. Administrators configure replication, monitor WAL
replay, prepare promotion procedures and fence the former primary.
Supported configurations allow role-aware endpoint selection and selected
replica read paths.

**Benefit:** the filesystem can use database HA infrastructure rather
than a separate physical-file synchronization system.

Standby replay may lag, and a process-local read barrier is not a global
freshness guarantee. FOD is not an automatic promotion, consensus or
independent multi-primary synchronization service. Failover does not
guarantee preservation of open descriptors or completion of all interrupted
operations. Remount and application reopen may be necessary. RPO/RTO depend
on deployment and measured recovery. See [architecture](architecture.md)
and [upgrades](upgrades.md).

## 10. Operations and centralized monitoring

Where administrators already operate PostgreSQL, database-backed storage
allows observation of capacity, WAL, connections, replica lag and wait
events alongside FOD mount health, errors, queues, memory and latency.

**Example:** investigate rising fsync latency by checking storage,
checkpoints, transaction pressure, caching and ownership conflicts across
the database and FOD layers rather than raising every limit.

FOD does not automatically tune PostgreSQL or supply a complete alerting
system. See [monitoring](monitoring.md) and
[PostgreSQL 18.7 / 32 KiB tuning](postgresql-tuning.md).

## Comparison with other approaches

| Approach | Natural fit | What distinguishes FOD |
| --- | --- | --- |
| ext4 / XFS and local SSD | Low latency, offline work, scratch files | A common database-managed resource instead of a local disk |
| NFS / SMB | Conventional file sharing, including other operating systems | Durable state and coordination in PostgreSQL; FOD is not an NFS/SMB server |
| S3 / object storage | Object API applications, scale and suitable retention policies | Linux path and file-operation interface through FUSE, not an S3 API |
| Application-managed BLOB/bytea storage | Custom SQL data models and transaction logic | Applications can use a mounted path instead of implementing their own file data model |
| rsync / copy synchronization | Separate copies, change transfers and offline tasks | One authoritative resource instead of reconciling independent copies |

These are architectural differences, not performance rankings. Whether
FOD is preferable depends on application needs and database operating costs.

## When another filesystem may be a better fit

- Offline access or the lowest possible local I/O latency.
- Workloads requiring complete POSIX compatibility, writable shared mmap
  or other specific operations. Strict direct I/O rejects mmap for relevant
  handles. Databases, VM disk images and critical applications on FOD need
  separate qualification; they are not general deployment recommendations.
- Public multi-tenant access by untrusted users with direct SQL access.
  A separate isolation design is required.
- Very large archives at minimal cost per TB. Account for database size,
  indexes, WAL, backups, replicas, CPU, network and restore duration.
  `max_fs_size_bytes` is not a physical disk usage ceiling.
- Transparent uninterrupted HA or independent multi-primary synchronization.
- Requirements for a turnkey DMS, OCR, versioning, S3, end-to-end encryption
  or backup product without additional tools.

## A safe first evaluation

Start with one isolated PostgreSQL primary, two test Linux hosts if shared
access is needed, and non-critical files. The reference build uses
PostgreSQL 18.7 with BLCKSZ=32 KiB; new FOD filesystems also default to
32 KiB logical blocks.

1. Check host and package compatibility in the [installation guide](linux-installation.md).
2. Prepare a dedicated database and configuration; secure credentials and connections.
3. Confirm the mount is actually present before writing.
4. Verify read, write, fsync, rename, permissions and cross-host conflicts.
   Verify SHA-256 after clean remount.
5. Test application behavior on connection loss and recovery from backup
   in isolation. Define latency and RPO/RTO objectives.
6. Measure realistic workload performance and capacity before changing settings.
   Use [configuration](configuration.md), [profiles](profiles.md) and
   [PostgreSQL tuning](postgresql-tuning.md).

Package access depends on repository permissions. Commercial use requires
a separate written agreement under the FOD license terms described in
the [README](../README.md).
