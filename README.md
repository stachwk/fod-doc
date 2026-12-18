# FOD — Filesystem On DataBaseEngine

<p align="center">
  <img src="assets/logo.png" alt="FOD — Filesystem On DataBaseEngine" width="420">
</p>

**A Linux filesystem backed by PostgreSQL, accessible through ordinary file and directory operations.**

[Polski](README.pl.md) · [Use cases](docs/use-cases.md) · [Linux installation](docs/linux-installation.md) · [Docker](docs/docker-ghcr.md) · [Configuration](docs/configuration.md)

FOD connects Linux applications to persistent file data and metadata in
PostgreSQL through FUSE. Applications use a mounted directory instead of
implementing SQL-based file storage themselves. PostgreSQL coordinates
shared filesystem operations across FOD clients.

## What is FOD?

FOD is designed for situations where files need to be managed as part of
a database-backed storage infrastructure, but applications still expect
a conventional filesystem. It bridges those two worlds: applications
work with files and directories, while PostgreSQL maintains persistent
file contents, metadata and shared coordination state.

For example, an application that saves a report to a mounted directory
does not have to serialize that report into its own database table.
It can use ordinary Linux file operations through FUSE. A second Linux
host connected to the same FOD filesystem can access the shared resource
according to the filesystem's permissions and consistency rules.

The database is the authoritative storage layer, not merely a catalogue
of files that live on an unrelated disk. This makes PostgreSQL backup,
recovery, replication and administration relevant to the file data itself.

FOD is aimed at Linux users, developers, administrators and technical
teams who want centralized storage without requiring every application
to implement a database-specific file interface.

## How does it work?

```text
Linux workstation       Processing server       Linux application host
        |                       |                         |
     FOD/FUSE                FOD/FUSE                  FOD/FUSE
        |                       |                         |
        +-----------------------+-------------------------+
                                |
                    PostgreSQL primary
               file data | metadata | coordination
                        /                 \
             optional standby       managed backup / WAL
```

Each client exposes a mount such as `/mnt/fod`. PostgreSQL stores the
persistent state and coordinates conflicting operations across hosts.
FOD can buffer writes and cache reads locally to reduce database
round trips; buffered data is not necessarily durable until the required
synchronization and commit have completed. Read visibility depends on the
chosen cache and consistency settings.

The database server can run on a different machine from the applications.
Administrators can maintain that server and its storage independently of
the mounting clients. Standby replication, backups and recovery are
configured separately; they are not automatically enabled by mounting FOD.

## Why use PostgreSQL to store files?

- **One authoritative resource.** Multiple Linux computers can work with
  the same filesystem instead of maintaining independently synchronized
  copies. Shared write ownership and conflicts are coordinated centrally.
- **Familiar application interface.** Programs that use supported Linux
  filesystem operations can work with ordinary paths. They do not need
  to implement their own BLOB storage or database-specific file protocol.
- **Database-oriented data protection.** The committed state of stored
  files and metadata can be included in PostgreSQL backup and recovery
  procedures. A separate restored instance can be used to inspect and
  recover an earlier collection, subject to the available backup and WAL.
- **Separation of compute and storage.** Processing jobs can run on
  different hosts while maintaining a common repository of input files
  and completed outputs.
- **Operational visibility.** Administrators can investigate filesystem
  performance together with database connections, transactions, locks,
  WAL, checkpoints and disk usage.
- **Controlled consolidation.** The optional indexing workflow can
  catalogue existing accessible file collections, identify identical
  content and plan imports without deleting the original files.

These are architectural benefits, not claims that database-backed I/O
is always faster, more compact or more reliable than conventional storage.
The result depends on the application, network, PostgreSQL deployment and
operational procedures.

## What can FOD help you do?

| Your need | How FOD helps |
| --- | --- |
| Shared files across Linux computers | Mount one PostgreSQL-backed filesystem across hosts; central coordination handles conflicting changes. |
| Documents, photos and project archives | Maintain durable collections behind ordinary Linux file paths instead of scattered copies. |
| Automation and data processing | Share input files and completed reports, exports and processing results across execution hosts. |
| Research and technical projects | Keep datasets and experiment outputs independent of individual compute hosts. |
| Catalogue distributed collections | Use fod-indexer to scan accessible paths, hash content, identify duplicates and plan non-destructive imports. |
| Integrate with search, OCR or AI tools | Supply a versioned metadata catalogue and revalidated source reads to separate applications. |
| Backup and recovery | Apply PostgreSQL backup and PITR procedures to committed file data and metadata. |
| Controlled large-file copy | Use the dedicated whole-file workflow with durable progress, subject to strict admission and helper availability. |
| Replicated storage and operations | Combine one authoritative primary with administrator-managed standbys, monitoring and recovery. |

FOD is useful when database-centered storage and coordination matter more
than the simplicity and latency of a conventional local disk. It is not a
universal local filesystem replacement, an offline synchronization service
or an automatic multi-primary HA solution.

[Read the detailed use-case guide](docs/use-cases.md) for ten scenarios, example workflows, comparisons with NFS/SMB, S3 and local disks, and limitations. These are possible uses, not certified application deployments.

## Practical examples

### A shared archive for several computers

A user has documents, scans and photos scattered across several disks
and computers. The optional fod-indexer can catalogue accessible
sources and identify duplicate content. After reviewing an import plan,
the user can consolidate selected files in FOD while keeping the
original collections intact. The new archive can be mounted on several
Linux computers. It is not a photo gallery or document management system;
those interfaces may be provided by separate applications.

### A repository for automated processing

One host collects data and places inputs in a shared directory.
Another host generates reports, converts documents or runs analyses.
Completed results are published under agreed names and made available
to other hosts. Temporary, high-intensity scratch I/O can remain on
local disks. FOD supplies shared storage, while the application
coordinates jobs, completion markers, retries and synchronization.

### Recovering a collection after an accidental change

An administrator maintains PostgreSQL backups and WAL archives. After
an unintended deletion, a suitable recovery point can be restored to
an isolated database. The recovered filesystem is checked and the
required files exported without overwriting the active installation.
This requires a tested backup strategy and compatible PostgreSQL build;
FOD does not provide automatic file history or immutable backups.

### A file catalogue for other applications

A search or analysis tool can use fod-indexer's versioned JSON interface
to discover indexed files, metadata and verified source reads. It can
then perform its own extraction, OCR, classification or AI processing.
These functions belong to the external application, not FOD itself.

See the [complete use-case guide](docs/use-cases.md) for additional
scenarios, including replicated deployments and controlled large-file
copy recovery.

## How does FOD compare to other storage approaches?

| Approach | Main purpose | FOD's distinction |
| --- | --- | --- |
| Local ext4 / XFS | Low-latency access to local storage | Persistent state and coordination live in PostgreSQL, accessible to multiple Linux hosts. |
| NFS / SMB | Conventional network file sharing | FOD is database-backed storage through FUSE, not an NFS or SMB server. |
| S3 / object storage | Access objects through an object API | FOD exposes Linux file and directory operations rather than an S3 API. |
| Application-managed BLOB storage | Store binary values through application SQL | Applications can use mounted file paths rather than implement their own storage schema. |
| File synchronization | Maintain separate copies across machines | FOD clients use one authoritative filesystem rather than reconcile independent copies. |

Use FOD when centralized database administration, shared coordination
and recovery are important enough to justify database and network
overhead. Keep a conventional filesystem when local latency, offline
operation or specific filesystem semantics are the dominant requirements.

## Deployment and runtime at a glance

| Component | FOD 3.5.22 |
| --- | --- |
| Client operating system | Linux kernel 6.17.0 or newer; published binaries for x86-64 |
| Filesystem interface | FUSE, statically linked libfuse 3.18.3 |
| External mount helper | fusermount3 >= 3.18.2; 3.18.3 verified |
| Reference database | PostgreSQL 18.7 compiled with 32 KiB pages |
| FOD filesystem geometry | New filesystems default to 32 KiB logical blocks; existing geometry is preserved |
| Deployment | Native DEB/RPM or Docker client |
| Coordination | One authoritative writable PostgreSQL primary; optional physical standbys |

The database page size and FOD logical storage block size are independent.
The 32 KiB PostgreSQL variant requires a compatible build and data directory.
Docker does not bypass the host kernel requirement. A package that installs
successfully does not by itself prove that mounting is supported.

For the distribution matrix and deployment requirements, read
[Linux installation](docs/linux-installation.md). For configuring
PostgreSQL, memory budgets and FOD workers, see
[PostgreSQL 18.7 / 32 KiB tuning](docs/postgresql-tuning.md).

## Important limitations

FOD is not an offline synchronization service, a turnkey NAS appliance,
a complete POSIX certification, a backup scheduler or an automatic HA
orchestration system. Direct SQL access to storage internals can bypass
filesystem permissions; use trusted infrastructure and restricted
database roles. Do not equate transaction-level coordination with
atomic multi-file application transactions.

Measure database storage, WAL, backups, network traffic and latency before
choosing FOD for very large archives or demanding workloads. Database
files, VM images, writable shared mmap and other specialized applications
require separate compatibility tests. Avoid reducing durability or
weakening distributed ownership to obtain higher benchmark throughput.

## Start here

| Step | Guide |
| --- | --- |
| 1. Understand the system | [Architecture](docs/architecture.md) |
| 2. Install a first instance | **[Step-by-step first installation](docs/first-install.md)** · [Linux requirements and native packages](docs/linux-installation.md) · [Docker and GHCR](docs/docker-ghcr.md) |
| 3. Understand settings | [Runtime configuration](docs/configuration.md) · [Parameter reference](docs/parameters.md) |
| 4. Prepare your INI | [Example configuration](examples/fod_config.example.ini) · [Configuration profiles](docs/profiles.md) |

For database configuration and joint FOD tuning, see [PostgreSQL 18.7 / 32 KiB tuning](docs/postgresql-tuning.md).

For operational guidance, see [Troubleshooting](docs/troubleshooting.md) and
[Backup and recovery](docs/backup-recovery.md) · [Monitoring](docs/monitoring.md) · [Security](docs/security.md) · [Step-by-step upgrade](docs/upgrade-walkthrough.md) · [Upgrades and migrations](docs/upgrades.md).

Start with an isolated single-primary deployment and non-critical files.
Validate application compatibility, permissions, backup/restore and recovery
before using important data. A standby does not replace a backup.

## Documentation applicability

Current source release: **FOD 3.5.36** (2026-12-18), schema **44**. Native
packages remain at **FOD 3.5.22** (2026-12-15). The separately published client
image is **3.5.28**, manifest digest
`sha256:328fafa639fbf23e887722ebce85fc9941ea2910cf969ae46b00fbd6a4c94f59`.
Its image-only build preflight passed; the 3.5.27 client passed a controlled
mounted restart and SHA-256 persistence check, while the 3.5.28 image has not
yet had a mounted deployment test. The examples use PostgreSQL image
`ghcr.io/stachwk/postgres-18-fod-32k:18.7`. Check tags before deployment and pin
exact tags for repeatable installations.

The 3.5.36 `fod.install` defaults to client 3.5.28. Use `--version 3.5.27` to select the previous image. A dry run shows the pinned digest without contacting GHCR.

New client installations use `/srv/fod/mounts/fod/<project>/<session>`. The session identifier depends on the installation path and database connection settings. For a new installation, `--mount-dir` selects an exact unused path.

Use `./fod.install install client` (or `install`) for an existing FOD database. Use `./fod.install install pg` to plan a new PostgreSQL 18.7 server with 32 KiB pages. Add `--apply --start` to create and start it. The defaults require a new directory `/opt/fod-pg`, container `fod-primary-1` and network `fod_default`. An empty local bridge owned by the FOD Compose project or labeled for this installation can be reused. Existing database volumes are not attached. Credentials are in `.env` and persistent data in `data/`. Initialize the FOD schema separately before mounting.

Use `sudo ./fod.install status` to check the services, container and mount. If the state is `PREPARED` after an in-place installation, run `sudo ./fod.install install --in-place --apply --start` with the original options.

Run `sudo ./fod.install uninstall --dry-run` to identify the managed client. After stopping the client, use `sudo ./fod.install uninstall --apply` to remove its exited container and both FOD systemd units. Configuration, the shared bind mount and PostgreSQL data are preserved.

Use `sudo ./fod.install uninstall client --stop --apply` to request a graceful client stop before removal. `fod` is an alias for `client`. Use `sudo ./fod.install uninstall pg --apply` only for a stopped container matching the image and data directory of `install pg`. The network and data directory are retained.

Default values and supported behavior may change between FOD releases. When
upgrading, review the configuration example shipped for the target release.

## Current capabilities and limits

FOD **3.5.28** uses PostgreSQL schema **44** and supports PostgreSQL-coordinated whole-file copying with explicit resume/abandon behavior; see [architecture](docs/architecture.md#whole-file-copy-and-recovery). It supports an optional byte budget for the process-local recent-write cache; the setting and its limits are described in the [configuration guide](docs/configuration.md#buffering-and-cache-settings). The 3.5.28 client image includes static libfuse 3.18.3 and private libpq 18.7. Since 3.5.21, the FUSE worker default is 8 and the accepted range is 2–256; explicit single-worker settings are rejected.

[Release and native packages](https://github.com/stachwk/fod/releases/tag/v3.5.22) (repository access required): DEB amd64 built and installation-tested on Ubuntu 25.10 (glibc >= 2.39), RPM EL9 x86_64 built and installation-tested on Rocky Linux 9, with SHA256SUMS. Native packages require a compatible external fusermount3 helper (3.18.3 verified) and Linux >= 6.17. Ubuntu 25.10 is the build/test environment, not a recommended new deployment (EOL). Rocky 9's stock kernel is below the FOD minimum. See [Docker installation](docs/docker-ghcr.md) for the image digest and runtime requirements.

## Scope and license

This repository contains public architecture, configuration and deployment
guidance. It does not publish source code, internal plans, test journals,
private host details or raw benchmark reports.

FOD is provided under BSL 1.1. Non-commercial use is allowed; commercial use
requires a separate written agreement with the rights holder. This public
documentation does not grant additional rights to the software. The source and
full license text are not part of this documentation repository.

The primary documentation language is English. Polish translations are
available as [`README.pl.md`](README.pl.md) and pages ending in `.pl.md` under
[`docs/`](docs/).

## Keeping documentation current

Public guidance is maintained alongside changes to FOD configuration and
user-visible behavior. When settings change, update their descriptions and
the example INI in the same work cycle. Test-only and diagnostic controls that
are not part of the user-facing contract are intentionally omitted from the
shareable example.
