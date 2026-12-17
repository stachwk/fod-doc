# First FOD installation — from a clean host to a verified mount

[Home](../README.md) · [Polski](first-install.pl.md) · [Detailed Docker guide](docker-ghcr.md) · [Troubleshooting](troubleshooting.md)

**Scope:** FOD 3.5.22, PostgreSQL 18.7 (32 KiB image), schema 44. This is a **first-install walkthrough** for one x86-64 Linux host, one PostgreSQL primary, and one FOD client using Docker Compose. It is not an upgrade or production deployment procedure.

> **Validation status:** Commands are based on the published `examples/docker-single/` files and the existing Docker guide. A manual first-install run passed on lt7300 (2026-12-17), but not on an independent clean host. A restart test revealed an unresolved Docker/FUSE mount lifecycle issue. Do not treat it as a certified deployment.

## 1. Check prerequisites

You need x86-64 Linux, **kernel 6.17.0 or newer**, `/dev/fuse`, rootful Docker Engine with Compose v2, and sudo privileges:

```bash
uname -m
uname -r
test -c /dev/fuse && echo FUSE_DEVICE_PRESENT
grep -w fuse /proc/filesystems
sudo docker version
sudo docker compose version
```

Expect `x86_64`, a supported kernel, `FUSE_DEVICE_PRESENT`, and working Docker/Compose. **Stop if any requirement fails.** See the [Docker guide](docker-ghcr.md#complete-ubuntu-host-setup) for installing Docker on Ubuntu.

## 2. Copy the reference deployment

```bash
sudo git clone https://github.com/stachwk/fod-doc.git /opt/fod-doc
sudo install -d -o root -g root -m 0755 /opt/fod
sudo cp -a /opt/fod-doc/examples/docker-single/. /opt/fod/
cd /opt/fod || exit 1
sudo cp .env.example .env
sudo cp fod.ini.example fod.ini
sudo chown root:root .env fod.ini
sudo chmod 0600 .env fod.ini
```

Expect `compose.yaml`, `.env`, and `fod.ini` under `/opt/fod`. If either destination directory already contains a deployment, stop rather than overwriting it.

## 3. Set passwords and verify configuration

```bash
sudoedit /opt/fod/.env
sudoedit /opt/fod/fod.ini
```

Replace `POSTGRES_PASSWORD` and `FOD_SCHEMA_ADMIN_PASSWORD` with **different random secrets** (generate each with `openssl rand -hex 32`). Keep the example image tags `ghcr.io/stachwk/fod-client:3.5.22` and `ghcr.io/stachwk/postgres-18-fod-32k:18.7`, database `foddbname`, user `foduser`, and `FOD_MOUNT_DIR=/srv/fod/mount`.

In `fod.ini`, keep `[database] host=primary`, `port=5432`, `dbname=foddbname`, `user=foduser` and `[fod] allow_other=false`. Compose supplies the database password through the environment; do not copy it into the INI.

```bash
cd /opt/fod || exit 1
sudo docker compose config --quiet
```

Expect exit code 0. Note that Compose syntax validation **does not verify** that sample passwords were replaced. Check them locally without printing secrets. Do not paste the unredacted `docker compose config` output into issue reports; it may contain secrets.

## 4. Prepare a new empty shared mountpoint

```bash
sudo install -d -o root -g root -m 0755 /srv/fod/mount
sudo find /srv/fod/mount -mindepth 1 -maxdepth 1 -print -quit
findmnt --mountpoint /srv/fod/mount
```

**Stop if the directory contains anything or is already mounted.** Do not repeat `mount --bind` on an existing mount: it stacks mount layers. Never unmount an active FUSE client. For a new empty directory only:

```bash
sudo mount --bind /srv/fod/mount /srv/fod/mount
sudo mount --make-rshared /srv/fod/mount
findmnt -T /srv/fod/mount -o TARGET,PROPAGATION
```

Expect `shared` propagation. This bind mount is not persistent across reboot. Use the [systemd setup](docker-ghcr.md#start-compose-automatically-after-reboot) for persistent operation.

## 5. Start and check PostgreSQL

```bash
cd /opt/fod || exit 1
sudo docker compose pull
sudo docker compose up -d --wait primary
sudo docker compose ps
sudo docker compose exec -T primary psql -X -U foduser -d foddbname -Atqc 'SHOW block_size'
```

Expect a healthy `primary` and `32768` for the PostgreSQL page size. On failure inspect `sudo docker compose logs --tail=100 primary`. PostgreSQL page size and FOD logical block size are separate settings.

## 6. Initialize the FOD schema once

**Only for a deliberately new, empty database. Never rerun initialization as an upgrade or repair shortcut.**

```bash
cd /opt/fod || exit 1
sudo docker compose --profile init run --rm fod-init
```

Expect exit code 0. If initialization fails, inspect the cause before attempting anything else; do not delete the database volume.

## 7. Start the FOD client and verify the actual mount

```bash
cd /opt/fod || exit 1
sudo docker compose up -d --wait fod
sudo docker compose ps
sudo docker compose logs --tail=80 fod
findmnt -T /srv/fod/mount -o TARGET,SOURCE,FSTYPE,PROPAGATION
sudo docker exec fod-client /bin/sh -c 'awk '\''$2 == "/mnt/fod" && $3 ~ /^fuse/ {found=1} END {exit !found}'\'' /proc/mounts'
```

Expect a healthy FOD service, a FUSE mount at `/mnt/fod` inside the container, and a host-visible FUSE mount at `/srv/fod/mount` (not merely the underlying bind mount). **Do not write to the host directory until you verify the FUSE mount.** If the mount exists only in the container, check `rshared` propagation.

## 8. Verify read/write with disposable data

Run only after step 7 succeeds:

```bash
sudo docker exec fod-client /bin/sh -c '
  awk '\''$2 == "/mnt/fod" && $3 ~ /^fuse/ {found=1} END {exit !found}'\'' /proc/mounts || exit 1
  printf "FOD first install verification\n" > /mnt/fod/fod-first-install-check.txt || exit 1
  sync
  sha256sum /mnt/fod/fod-first-install-check.txt
  cat /mnt/fod/fod-first-install-check.txt
'
```

Expect the verification text and a SHA-256 checksum. This basic smoke test does **not** prove durability after remount or full POSIX compatibility. Follow the [Docker guide](docker-ghcr.md) for controlled unmount/remount verification before using important data.

## 9. Troubleshooting checkpoints

| Symptom | Next check |
| --- | --- |
| Old kernel or missing FUSE device | Host requirements; never bypass the kernel check. |
| Compose config fails | Passwords, `.env` syntax, and `fod.ini` presence. |
| PostgreSQL unhealthy | `sudo docker compose logs --tail=100 primary`; connection and block size. |
| Initialization fails | Credentials, schema state, init logs; do not delete volumes. |
| FOD mount invisible on host | `rshared`, bind mount, `findmnt`, `/proc/mounts`. |
| Restart fails with `mkdir /srv/fod/mount: file exists` | Possible stale FUSE mounts with `rshared`. Do not retry blindly; inspect container state, `findmnt --kernel --mountpoint /srv/fod/mount`, and logs. |
| `Transport endpoint is not connected` | Disconnected FUSE mount after client termination. Do not write to the path; confirm the client is stopped before considering an unmount. |
| Permission denied | `allow_other=false`, UID/GID and file permissions; do not use `chmod 777`. |

**Restart caveat (observed on lt7300, 2026-12-17):** `docker compose restart fod` failed with `mkdir /srv/fod/mount: file exists` and left disconnected propagated FUSE mounts on the host. Only after confirming the client had exited, one controlled `umount /srv/fod/mount` removed the related FUSE entries; `docker compose start fod` restored the mount with matching SHA-256. This is a **single recovery observation**, not a generic automated cleanup recipe. Inspect mount topology and ensure no active client before unmounting. Do not use lazy unmount, delete PostgreSQL volumes, or rerun initialization. Root cause remains unconfirmed. Keep `rshared` for container-to-host FUSE propagation; `rslave` is not a drop-in replacement.

See [troubleshooting](troubleshooting.md), [security](security.md), and [backup/recovery](backup-recovery.md).

## 10. Completion and next steps

The first-install smoke test is complete when PostgreSQL is healthy, FOD schema initialization succeeded, the FUSE mount is visible, and the disposable file can be written and read. **Before production use**, validate remount, backup/restore, secret handling, host reboot behavior, and application compatibility. Do not remove PostgreSQL volumes as a troubleshooting shortcut.

Continue with [Docker and persistent startup](docker-ghcr.md), [configuration parameters](parameters.md), and [upgrades](upgrades.md).
