# FOD with Docker images from GHCR

This guide covers the public FOD client and PostgreSQL images, host FUSE
requirements, and the supplied Compose examples. The FOD client image does not
include PostgreSQL; run the database and FUSE client as separate services.
See [Linux host compatibility](linux-installation.md) and
[PostgreSQL 18.7 / 32 KiB tuning](postgresql-tuning.md).

## Verified image versions

FOD client **3.5.28** was published in GHCR on **2026-12-18**. The image-only
build preflight passed for amd64. Private libpq 18.7, static libfuse 3.18.3.
Client manifest digest: `sha256:328fafa639fbf23e887722ebce85fc9941ea2910cf969ae46b00fbd6a4c94f59`.
The 3.5.27 client passed a controlled mounted restart and SHA-256 persistence
check. With 3.5.28, two-host checks covered FUSE writes, reads and rejection of writes on a `readonly` mount (EROFS).
The examples use PostgreSQL image `ghcr.io/stachwk/postgres-18-fod-32k:18.7`.

```text
ghcr.io/stachwk/fod-client:3.5.28
ghcr.io/stachwk/postgres-18-fod-32k:18.7
```

**Source/image compatibility:** the 3.5.28 client is built from FOD 3.5.28 sources, whose database schema contract is 44. The image-only preflight does not validate a mounted deployment. Verify the running database and take an appropriate backup before an intentional upgrade.

The Compose examples use the published FOD client image 3.5.28. The tag `3.5`
is a moving alias for the same manifest at publication time; use the exact
version tag or digest for repeatable deployments.

Use exact image tags for repeatable deployments. Series tags such as `3.5` are
moving aliases; verify the image version before deployment. A FOD source version does not prove that a matching image has
been published; verify new tags in GHCR. The PostgreSQL image uses
`BLCKSZ=32KiB`. This is PostgreSQL's page size, independent of FOD's storage
block size. Do not substitute the stock `postgres:18` image when 32 KiB pages
are required.

```bash
docker pull ghcr.io/stachwk/fod-client:3.5.28
docker pull ghcr.io/stachwk/postgres-18-fod-32k:18.7
```

Registry access depends on package permissions. If GHCR
requires authentication, use a GitHub token with package-read access; never
put it in Compose or an INI file.

The Compose files are demonstration configurations, not hardened production
templates. Review [security and hardening](security.md) first. Check registry
manifests for the host architecture before deployment:

```bash
docker buildx imagetools inspect ghcr.io/stachwk/fod-client:3.5.28
docker buildx imagetools inspect ghcr.io/stachwk/postgres-18-fod-32k:18.7
```

Record the returned digests; exact tags are not immutable. These commands
must succeed in your environment; a source build does not prove availability.

## libfuse and host requirements

The client image contains FOD linked with libfuse3 3.18.3 and the matching
`fusermount3`. The host supplies Linux's FUSE kernel interface, `/dev/fuse`,
and mount propagation. Host libfuse is not used by this container setup. Do
not mount host libfuse into the container or set a host `LD_LIBRARY_PATH` or
`PKG_CONFIG_PATH` for FOD; do not install a host SUID helper for the container.

Use a 64-bit Linux host with kernel 6.17.0 or newer, rootful Docker Engine,
Compose v2, `/dev/fuse`, and permission to grant the FOD container `SYS_ADMIN`.
Rootless Docker is not covered. The mountpoint must have `rshared`
propagation. The Compose examples use `apparmor=unconfined` because some host
profiles block FUSE; prefer a narrower host profile if it provides the required
access.

```bash
uname -r
test -c /dev/fuse && echo '/dev/fuse is available'
docker version
docker compose version
```

## Complete Ubuntu host setup

Install Docker Engine and Compose v2 from Docker's official Ubuntu repository.
For other distributions, use the vendor's installation instructions and
adjust the systemd paths below.

```bash
sudo apt update
sudo apt install ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

Run Docker with `sudo`, or add a trusted account to the `docker` group and
sign in again. That group grants root-equivalent access.

Clone this documentation repository and copy one deployment example:

```bash
sudo git clone https://github.com/stachwk/fod-doc.git /opt/fod-doc
sudo install -d -o root -g root -m 0755 /opt/fod
sudo cp -a /opt/fod-doc/examples/docker-single/. /opt/fod/
sudo cp /opt/fod/.env.example /opt/fod/.env
sudo cp /opt/fod/fod.ini.example /opt/fod/fod.ini
sudo chown -R root:root /opt/fod
sudo chmod 0600 /opt/fod/.env /opt/fod/fod.ini
sudoedit /opt/fod/.env
sudoedit /opt/fod/fod.ini
```

For a primary and standby, copy from `examples/docker-replicated` instead.
Set unique random values for `POSTGRES_PASSWORD`,
`FOD_SCHEMA_ADMIN_PASSWORD`, and, for replication,
`FOD_REPLICATION_PASSWORD` (for example, `openssl rand -hex 32`). Keep `.env`
and `fod.ini` private. The database and user in the INI must match
`POSTGRES_DB` and `POSTGRES_USER` in `.env`.

Create an empty persistent mountpoint and enable shared propagation:

```bash
sudo install -d -o root -g root -m 0755 /srv/fod/mount-single
sudo mount --bind /srv/fod/mount-single /srv/fod/mount-single
sudo mount --make-rshared /srv/fod/mount-single
findmnt -T /srv/fod/mount-single -o TARGET,PROPAGATION
sudo touch /opt/fod/fod-mount-session.lock
sudo chmod 0666 /opt/fod/fod-mount-session.lock
```

The Compose file bind-mounts this path as `rshared`. Set `FOD_MOUNT_DIR` in
`.env` to use another path. Give every database deployment its own mount
directory and a distinct `FOD_FUSE_FSNAME`; do not share one FUSE mountpoint
between databases. The directory must be empty before FOD mounts it. Keep the
session lock file in the Compose directory and do not replace it while the FOD
container is running.

### Start Compose automatically after reboot

Create `/etc/systemd/system/fod-mount-propagation.service` so Docker and the
host bind mount are ready before Compose:

```ini
[Unit]
Description=Prepare the FOD mount propagation
Requires=docker.service
After=docker.service
Before=fod-compose.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStartPre=/usr/bin/install -d -o root -g root -m 0755 /srv/fod/mount-single
ExecStart=/bin/sh -c '/usr/bin/mountpoint -q /srv/fod/mount-single || /usr/bin/mount --bind /srv/fod/mount-single /srv/fod/mount-single'
ExecStart=/usr/bin/mount --make-rshared /srv/fod/mount-single

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/fod-compose.service`:

```ini
[Unit]
Description=FOD Docker Compose
Requires=docker.service fod-mount-propagation.service
After=docker.service fod-mount-propagation.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/fod
ExecStart=/usr/bin/docker compose up --detach
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

Initialize the schema once before enabling the full Compose service. For a
single primary:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now fod-mount-propagation.service
cd /opt/fod
sudo docker compose up -d primary
sudo docker compose --profile init run --rm fod-init && sudo docker compose down
sudo systemctl enable --now fod-compose.service
sudo systemctl status fod-compose.service
```

For the replicated example, start `primary` and `replica1` before `fod-init`.
Docker restart policies can start an existing FOD container before this
systemd mount preparation on reboot. For systemd-managed deployments,
use a local Compose override with `services.fod.restart: "no"` (nested YAML)
and supervise recovery explicitly; test reboot and outage behavior. Run
`systemctl daemon-reload` after creating the units and before enabling them.
The systemd service does not initialize or delete FOD data; `docker compose
down` preserves named PostgreSQL volumes.

## Single PostgreSQL primary

The complete example is [`examples/docker-single/`](../examples/docker-single/).
From that directory, prepare local files and replace all placeholder
passwords. Prepare the files first:

```bash
umask 077
cp .env.example .env
chmod 600 .env
cp fod.ini.example fod.ini
chmod 600 fod.ini
```

Edit both files, prepare the empty shared mountpoint as described above, and
continue only on a fresh intended database. Check every command's exit status;
stop if initialization fails.

```bash
docker compose up -d primary
docker compose --profile init run --rm fod-init && docker compose up -d fod
docker compose ps
docker compose logs --tail=100 fod
findmnt -T /srv/fod/mount-single
```

The example publishes PostgreSQL on `127.0.0.1:55441`. Do not expose it on
all host interfaces without a deliberate firewall and TLS configuration.
`fod-init` initializes FOD with 32,768-byte storage blocks; this is separate
from PostgreSQL's 32 KiB `BLCKSZ`. Verify the exact mountpoint and FUSE
filesystem type/source (not merely the underlying bind mount) before using it.
The Compose healthcheck matches `FSTYPE=fuse` and the configured
`FOD_FUSE_FSNAME`, which identifies this database deployment. Run the
following only on disposable
data after confirming the intended mount identity:

```bash
if findmnt -rn -T /srv/fod/mount-single -o TARGET,FSTYPE | grep -Eq '^/srv/fod/mount-single fuse(3|[.].*)?$'; then
  sudo mktemp /srv/fod/mount-single/fod-test.XXXXXXXX
else
  echo 'ERROR: expected FUSE mount not found' >&2
fi
```

The example has `allow_other=false`. With rootful Docker, host users do not
automatically gain access. Set `allow_other=true` and configure file
permissions only when access by other host users is intended; this option
does not grant file permissions by itself.

## PostgreSQL primary and standby

The complete example is
[`examples/docker-replicated/`](../examples/docker-replicated/). It runs one
primary and one physical standby; each additional standby needs its own slot,
volume and service.

```bash
cd examples/docker-replicated
cp .env.example .env
chmod 600 .env
cp fod.ini.example fod.ini
chmod 600 fod.ini
```

Edit both files and replace the replication credentials. This example uses a
mountpoint distinct from the single-primary example; keep both its path and
`FOD_FUSE_FSNAME` unique to this database:

```bash
sudo install -d -o root -g root -m 0755 /srv/fod/mount-replicated
sudo mount --bind /srv/fod/mount-replicated /srv/fod/mount-replicated
sudo mount --make-rshared /srv/fod/mount-replicated
sudo touch fod-mount-session.lock
sudo chmod 0666 fod-mount-session.lock
findmnt -T /srv/fod/mount-replicated -o TARGET,PROPAGATION
```

Use a fresh intended database and standby volume.

```bash
docker compose up -d primary
docker compose up -d replica1
docker compose ps
```

The standby runs `pg_basebackup` and joins streaming replication. A nonempty
standby data directory without PG_VERSION is rejected rather than erased;
inspect it and provision a fresh volume after an interrupted bootstrap. Check role,
replication state and PostgreSQL page size on each server:

```bash
docker compose exec primary psql -U foduser -d foddbname \
  -c "SELECT application_name, state FROM pg_stat_replication"
docker compose exec primary psql -U foduser -d foddbname -c "SHOW block_size"
docker compose exec replica1 psql -U foduser -d foddbname \
  -c "SELECT pg_is_in_recovery()"
docker compose exec replica1 psql -U foduser -d foddbname -c "SHOW block_size"
```

Expect `state = streaming`, `pg_is_in_recovery() = true`, and
`block_size = 32768`. Then initialize FOD and start the mount:

```bash
docker compose --profile init run --rm fod-init && docker compose up -d fod
docker compose logs --tail=100 fod
findmnt -T /srv/fod/mount-replicated
```

The sample FOD INI lists `primary` under `primary_hosts` and `replica1` under
`replica_hosts`. Endpoint routing is enabled; replica read routing remains
disabled by default. FOD does not promote a new primary. This example is not
automatic failover and does not protect against host loss when both database
servers run on one machine. Failover needs a separately tested promotion and
fencing mechanism, while FOD endpoints must preserve one logical write order.

## Multi-host PostgreSQL with the public installer

Run commands from [fod-install](https://github.com/stachwk/fod-install) on both hosts. Check that `./fod.install --help` lists `master` and `slave`. Without `--mode`, PostgreSQL runs standalone. Substitute your LAN addresses, SSH account and home directory. Restrict ports to trusted hosts and configure TLS. Start the primary on host A.

```bash
sudo ./fod.install install pg --mode master --target /opt/fod-pg \
  --publish-port 15432 --bind-address 192.0.2.10 --apply --start
```

On A, transfer credentials to a new file on B. SSH only transfers the file. PostgreSQL connects directly over Docker published ports.

```bash
sudo grep -E '^(POSTGRES_DB|POSTGRES_USER|POSTGRES_PASSWORD|FOD_REPLICATION_USER|FOD_REPLICATION_PASSWORD)=' /opt/fod-pg/.env \
  | ssh operator@192.0.2.20 'umask 077; set -C; cat > /home/operator/fod-primary.env'
```

Start the replica on B. Additional replicas share the replication account but need distinct target paths and container names. Use different ports on the same address. Replication is asynchronous with no automatic promotion.

```bash
sudo ./fod.install install pg --mode slave --target /opt/fod-pg-slave-b \
  --pg-container fod-pg-slave-b --network fod-pg-b \
  --primary-host 192.0.2.10 --primary-port 15432 \
  --replication-env-file /home/operator/fod-primary.env \
  --publish-port 15442 --bind-address 192.0.2.20 --apply --start
```

Once the server is ready, initialize schema 44 once on A in the new empty database. The schema replicates to B.

```bash
sudo ./fod.install init pg --target /opt/fod-pg \
  --pg-container fod-pg-primary-1 --network fod-pg-network
```

On B, the local container provides credentials and the tool for checking the schema. Both clients connect to the primary on A because even `readonly` updates session and open-file lease state. The replica at `192.0.2.20:15442` serves SQL reads. A standby alone cannot support a FOD mount.

```bash
sudo ./fod.install install client --target /opt/fod-client-rw-b \
  --mode readwrite --pg-container fod-pg-slave-b \
  --pg-host 192.0.2.10 --pg-port 15432 --network fod-pg-b \
  --apply --start

sudo ./fod.install install client --target /opt/fod-client-ro-b \
  --mode readonly --pg-container fod-pg-slave-b \
  --pg-host 192.0.2.10 --pg-port 15432 --network fod-pg-b \
  --apply --start
```

Find the mount paths with `sudo ./fod.install status --target /opt/fod-client-rw-b` and repeat for `/opt/fod-client-ro-b`. Confirm both FUSE mounts, write a test file through RW and read it through RO. Writing through RO should return `EROFS`. Two-host checks covered 3.5.28 clients. The full procedure on fresh hosts has not been tested.

## Run the FOD client on another host

Compose service names resolve only within that Compose network. A client on a
different host must use reachable DNS names or addresses and the published
database ports. For example:

```ini
[database]
host = pg-primary.example.net
port = 55441
primary_hosts = pg-primary.example.net:55441
replica_hosts = pg-replica1.example.net:55442
```

Restrict the ports with a firewall to FOD and replication hosts. Configure TLS
in `[database]` with `sslmode`, `sslrootcert`, and optional client
certificates. Do not expose PostgreSQL to the public Internet. Docker bridge
networks do not connect separate physical hosts.

## Check libfuse and troubleshoot mounts

For connection, schema, permission, capacity and recovery issues, see the
[troubleshooting guide](troubleshooting.md).

Check the client binary and helper inside the FOD image:

```bash
docker run --rm ghcr.io/stachwk/fod-client:3.5.28 /bin/sh -c \
  '/usr/bin/fod-rust-fuse --version; fusermount3 --version'
```

Expected output includes `libfuse3: 3.18.3 (static)` and
`fusermount3 version: 3.18.3`. This reads the image, not the host's system
libfuse.

```bash
docker run --rm --device /dev/fuse --cap-add SYS_ADMIN \
  --security-opt apparmor=unconfined \
  ghcr.io/stachwk/fod-client:3.5.28 fod-container-preflight --runtime
```

The preflight checks `/dev/fuse` visibility and container permissions. If
mounting is denied, check the kernel, host mount propagation and AppArmor.
With an `rshared` bind, a container preflight can report `shared shared`;
inspect the host using `findmnt -T /srv/fod/mount-single` and verify the FUSE mount
is visible there with `shared` propagation.

If the container cannot see `fusectl`, the hang guard still probes `statfs`.
When a probe times out, `fod-bootstrap` terminates the FUSE frontend and
detaches the mount; Docker may restart the container according to its restart
policy. Without a visible connection ID, FOD cannot abort through `fusectl` or
report pending request counts. Do not mount the entire host
`/sys/fs/fuse/connections` tree writable in the container; this would expose
other host FUSE connections. The runtime preflight does not simulate a hung
`statfs`.

## Stop containers and retain PostgreSQL data

`docker compose down` stops the services and preserves named volumes. Do not
use `docker compose down -v` unless you intend to delete the primary and
replica database data. Before upgrading images, make and verify a backup;
pulling an image and upgrading the FOD schema are separate operations.

The host can retain propagated FUSE layers after an unclean container stop.
Managed FOD startup checks the stopped container, configured database identity,
exact FUSE type/source/path and shared lifecycle lock before it performs an
ordinary `umount` of a stale layer. A frontend/startup session lock prevents a
concurrent container start from racing that check. Raw Compose users must stop
the complete deployment and verify the exact session identity and mount stack
before taking any recovery action; if any part is ambiguous, leave mounts
untouched and contact the operator. Recovery checks mount parent IDs and the
exact session identity. It can remove a linear chain containing the verified
FUSE session and host bind layers; after ordinary `umount`, surviving entries
may be reparented by Linux, but their filesystem/device/source/root and shared
peer group must remain unchanged. New rows, branches or identity changes stop
recovery before another unmount. Inspect the mount with:

Orphans from FOD 3.5.23 and earlier have the generic source `fod` and no shared
startup lock. FOD 3.5.25 deliberately refuses to unmount them automatically;
leave such a mount untouched for an operator-controlled migration. New managed
deployments use a database-specific mount path and source.

```bash
findmnt -T /srv/fod/mount-single -o ID,MAJ:MIN,TARGET,SOURCE,FSTYPE,PROPAGATION
```

Do not run a generic unmount loop against this path. Preserve the underlying
host bind mount and its `rshared` propagation for the next start. Remove that
bind mount only when retiring the host configuration and no FOD container is
running.
