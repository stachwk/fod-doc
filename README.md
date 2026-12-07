# FOD — Filesystem On DataBaseEngine

<p align="center">
  <img src="assets/logo.png" alt="FOD — Filesystem On DataBaseEngine" width="420">
</p>

**A Linux filesystem backed by PostgreSQL, accessible through ordinary file and directory operations.**

[Polski](README.pl.md) · [Use cases](docs/use-cases.md) · [Installation](docs/docker-ghcr.md) · [Configuration](docs/configuration.md)

FOD connects Linux applications to persistent file data and metadata in
PostgreSQL through FUSE. Applications use a mounted directory instead of
implementing SQL-based file storage themselves. PostgreSQL coordinates
shared filesystem operations across FOD clients.

## What can FOD help you do?

| Your need | How FOD helps |
| --- | --- |
| Share files across Linux computers | Mount the same database-backed filesystem on multiple hosts, with PostgreSQL coordinating conflicting operations. |
| Centralize documents and application files | Keep persistent contents and metadata in a managed database while applications use familiar paths. |
| Integrate file storage with database operations | Use PostgreSQL backup, monitoring and replication infrastructure, with a tested recovery procedure for the complete required database state. |
| Organize scattered collections | Use the optional indexer to catalogue filesystem-backed sources, identify identical content and prepare non-destructive imports. |
| Recover interrupted large file copies | Use the dedicated whole-file copy workflow with durable progress and explicit resume or abandon, subject to strict I/O and ownership requirements. |

FOD is useful when database-centered storage and coordination matter more
than the simplicity and latency of a conventional local disk. It is not a
universal local filesystem replacement, an offline synchronization service
or an automatic multi-primary HA solution.

Read [practical use cases and limitations](docs/use-cases.md) before choosing
a deployment model.

## Start here

| Step | Guide |
| --- | --- |
| 1. Understand the system | [Architecture](docs/architecture.md) |
| 2. Install a first instance | [Docker and GHCR](docs/docker-ghcr.md) |
| 3. Understand settings | [Runtime configuration](docs/configuration.md) · [Parameter reference](docs/parameters.md) |
| 4. Prepare your INI | [Example configuration](examples/fod_config.example.ini) · [Configuration profiles](docs/profiles.md) |

For operational guidance, see [Troubleshooting](docs/troubleshooting.md) and
[Backup and recovery](docs/backup-recovery.md) · [Monitoring](docs/monitoring.md) · [Security](docs/security.md) · [Upgrades and migrations](docs/upgrades.md).

Start with an isolated single-primary deployment and non-critical files.
Validate application compatibility, permissions, backup/restore and recovery
before using important data. A standby does not replace a backup.

## Documentation applicability

The configuration and architecture guidance was checked against FOD source
version **3.4.676** on **2026-12-07**. The latest exact FOD client image
verified in GHCR for this update is **3.4.659**; image tags are listed
separately because source changes may be newer than published images. The
examples use PostgreSQL image `ghcr.io/stachwk/postgres-18-fod-32k:18.7`.
Check the image tags before deployment and pin exact tags for repeatable
installations.

Default values and supported behavior may change between FOD releases. When
upgrading, review the configuration example shipped for the target release.

## Current capabilities and limits

Source **3.4.676** requires PostgreSQL schema **44**. It provides PostgreSQL-coordinated whole-file copying with explicit resume/abandon behavior; see [architecture](docs/architecture.md#whole-file-copy-and-recovery). Changes in 3.4.667–3.4.676 focus on buffered-write correctness, reduced redundant copies, and measured PostgreSQL compression/WAL behavior. These are implementation and diagnostic improvements, not a new default tuning recommendation or a published Docker image guarantee.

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
