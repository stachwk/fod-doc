# FOD — user documentation

FOD (Filesystem On DataBaseEngine) exposes a filesystem through Linux FUSE and
stores persistent metadata and file contents in PostgreSQL. This repository is
the public user-documentation project. The FOD source and internal engineering
material remain in a separate private repository.

## Start here

- [Architecture](docs/architecture.md) — components, data flow and operating
  boundaries.
- [Docker and GHCR](docs/docker-ghcr.md) — host setup, FOD and PostgreSQL
  containers, and single-primary or primary/standby examples.
- [Runtime configuration](docs/configuration.md) — INI sections, precedence,
  defaults and setting descriptions.
- [Example configuration](examples/fod_config.example.ini) — a shareable INI
  template with placeholder credentials.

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
