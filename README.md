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

## Start here

| Step | Guide |
| --- | --- |
| 1. Understand the system | [Architecture](docs/architecture.md) |
| 2. Install a first instance | [Linux requirements and native packages](docs/linux-installation.md) · [Docker and GHCR](docs/docker-ghcr.md) |
| 3. Understand settings | [Runtime configuration](docs/configuration.md) · [Parameter reference](docs/parameters.md) |
| 4. Prepare your INI | [Example configuration](examples/fod_config.example.ini) · [Configuration profiles](docs/profiles.md) |

For database configuration and joint FOD tuning, see [PostgreSQL 18.7 / 32 KiB tuning](docs/postgresql-tuning.md).

For operational guidance, see [Troubleshooting](docs/troubleshooting.md) and
[Backup and recovery](docs/backup-recovery.md) · [Monitoring](docs/monitoring.md) · [Security](docs/security.md) · [Upgrades and migrations](docs/upgrades.md).

Start with an isolated single-primary deployment and non-critical files.
Validate application compatibility, permissions, backup/restore and recovery
before using important data. A standby does not replace a backup.

## Documentation applicability

Current published release: **FOD 3.5.22** (2026-12-15), schema **44**.
The exact client image `ghcr.io/stachwk/fod-client:3.5.22` was pulled and
verified. Configuration and architecture guidance retains its earlier
validation scope except for explicitly updated settings. The examples use PostgreSQL
image `ghcr.io/stachwk/postgres-18-fod-32k:18.7`. Check the image tags before
deployment and pin exact tags for repeatable installations.

Default values and supported behavior may change between FOD releases. When
upgrading, review the configuration example shipped for the target release.

## Current capabilities and limits

FOD **3.5.22** uses PostgreSQL schema **44** and supports PostgreSQL-coordinated whole-file copying with explicit resume/abandon behavior; see [architecture](docs/architecture.md#whole-file-copy-and-recovery). It supports an optional byte budget for the process-local recent-write cache; the setting and its limits are described in the [configuration guide](docs/configuration.md#buffering-and-cache-settings). The published 3.5.22 image includes static libfuse 3.18.3 and private libpq 18.7. Since 3.5.21, the FUSE worker default is 8 and the accepted range is 2–256; explicit single-worker settings are rejected.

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
