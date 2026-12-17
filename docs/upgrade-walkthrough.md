# FOD upgrade walkthrough — controlled procedure

[First installation](first-install.md) · [Upgrade and migration details](upgrades.md) · [Backup and recovery](backup-recovery.md) · [Polski](upgrade-walkthrough.pl.md)

**Purpose:** guide an existing FOD installation through inventory, rehearsal, shutdown, upgrade, and acceptance. **Never apply to production before rehearsing on a restored isolated copy.** Commands refer to the reference Compose deployment at `/opt/fod/compose.yaml`. Native deployments require a separate package/service procedure. This full upgrade walkthrough **has not been validated end-to-end on an existing installation**.

## 1. Classify the upgrade

Distinguish a client-only update, FOD schema migration, PostgreSQL minor/major upgrade, and storage geometry change. **Do not combine them automatically.** Mixed-version clients and downgrades are not presumed compatible. The `fod-init` service is for **first initialization only**, never upgrading.

## 2. Record the current state

```bash
cd /opt/fod || exit 1
sudo docker compose ps
sudo docker compose images
sudo docker compose config --services
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SHOW server_version'
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SHOW block_size'
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SELECT pg_is_in_recovery()'
```

**Expect:** known image versions and digests, PostgreSQL block size (32768 for the reference image), and `pg_is_in_recovery()=f` on the authoritative primary. Record the current FOD schema/minimum client version using `mkfs.fod status`, all mount hosts, and effective configuration. Do not expose secrets. **STOP** if the primary is ambiguous.

## 3. Back up, restore, and rehearse

Take a consistent backup of the complete required database state, roles, configuration, WAL, and data following [backup/recovery](backup-recovery.md). Restore into an **isolated environment**, verify it, and rehearse the exact upgrade and rollback. A successful dump alone does not establish recoverability.

**GO only if:** restore succeeds, target images and compatibility are confirmed, storage is sufficient, and all clients and the maintenance window are accounted for. Otherwise **STOP**.

## 4. Quiesce all clients and writers

Stop applications, finish operations, flush buffers, close handles and unmount FOD on **every host**. Disable automatic remount/restart. On the reference Compose host:

```bash
cd /opt/fod || exit 1
sudo docker compose stop fod
sudo docker compose ps
```

**Expect:** local FOD container stopped. This does **not** prove remote hosts are stopped. Verify no active sessions or conflicting ownership on the authoritative PostgreSQL primary; expired leases do not prove fencing. Take a final protected pre-upgrade backup.

## 5. Stage only the approved component

Keep protected copies of `.env`, `fod.ini`, Compose configuration and old image digests. Change **only** `FOD_CLIENT_IMAGE` in `.env` to a previously qualified target tag/digest. Do not update `POSTGRES_IMAGE` at the same time. Review configuration compatibility; explicit single-worker FUSE configuration is disallowed from FOD 3.5.21.

```bash
cd /opt/fod || exit 1
sudoedit .env
sudo docker compose config --quiet
sudo docker compose pull fod
```

**Expect:** valid configuration and a retrieved target image. Pulling an image **does not** upgrade the database schema.

## 6. Determine whether a schema migration is required

While **all** clients remain stopped, run the **matching target** `mkfs.fod status` using an approved restricted administrative workflow. Compare schema and minimum client version with release requirements. If `mkfs.fod upgrade` is required, **never** run `fod-init`; follow the [schema upgrade procedure](upgrades.md#3-client-and-schema-upgrade) once on the authoritative primary with a reviewed way of supplying the schema admin secret.

**STOP** for a failed migration, incomplete schema, wrong primary, active sessions, or unknown minimum client version. Do not attempt recovery by re-initializing, deleting the database volume, or editing migration tables manually.

## 7. Controlled start and acceptance

Only after schema, permissions, and client version have been verified:

```bash
cd /opt/fod || exit 1
sudo docker compose up -d fod
sudo docker compose ps
sudo docker compose logs --tail=100 fod
findmnt -T /srv/fod/mount -o TARGET,SOURCE,FSTYPE,PROPAGATION
sudo docker exec fod-client grep ' /mnt/fod ' /proc/mounts
```

**Expect:** healthy client and actual FUSE mounts on host and in container, without startup errors. Test write/read/**fsync** with disposable data and compare previously recorded checksums and metadata. Verify rename, unlink, permissions and multi-host behavior appropriate to the deployment. Then admit remaining compatible clients and applications gradually.

## 8. Failure, rollback, and completion

**Before schema changes**, reverting only the client image may be possible after compatibility verification. **After schema changes**, old clients may not work. The conservative rollback is restoring the validated pre-upgrade state and compatible old images in isolation, followed by a fenced cutover. Never allow concurrent writes to old and new primaries. Restoring an old backup can discard new writes.

**PASS only when:** schema and client minimums match, mounts are correct, data/metadata checks pass, no unexpected errors occur, and all client hosts are checked. Otherwise keep writes stopped and follow the [full migration procedure](upgrades.md).

**Separately:** PostgreSQL minor/major and 32 KiB geometry changes require independent rehearsed migration plans. Do not change the PostgreSQL image or reuse a data directory across incompatible builds as part of this walkthrough.
