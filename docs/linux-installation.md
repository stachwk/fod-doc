# Installing FOD on Linux

[Home](../README.md) · [Polski](linux-installation.pl.md) · [Docker](docker-ghcr.md) · [PostgreSQL tuning](postgresql-tuning.md)

Docker examples use client **3.5.28**. The table records **3.5.22** checks from 2026-12-15. Installing a package alone does not verify a working mount.

## FUSE host requirements

- Linux **6.17.0 or newer**, kernel FUSE support and `/dev/fuse`. Older kernels
  are rejected even when the client runs in a container.
- Released artifacts target **x86-64 (amd64)**; no validated ARM64 artifact.
- FOD embeds static libfuse 3.18.3. Native installations also need an external
  `fusermount3` helper (minimum 3.18.2; 3.18.3 recommended and verified).
  The Docker client includes it. Do not replace the distribution's libfuse.
- Native binaries need compatible glibc and libpq ABIs, not a Rust compiler
  at runtime. The supported deployment model runs the mount as root; access
  to mounted data is still subject to ownership, permissions and FOD settings.
- Access to authoritative PostgreSQL (reference 18.7/32 KiB, FOD schema 44).
  The Linux kernel minimum applies to the mounting client, not a separate
  database server.

## Distribution matrix

| Distribution / environment | Status for 3.5.22 |
| --- | --- |
| Ubuntu 25.10 | DEB built and install/remove tested in this userspace; mounted FOD tested with Linux 6.17. Not recommended for new production deployments: EOL 2026-07-09. |
| Ubuntu 26.04 LTS | Preferred new deployment candidate: Linux 7.0 meets the version floor. Native package and mount validation on this release remain outstanding. |
| Ubuntu 24.04 LTS | Candidate with a maintained HWE kernel >= 6.17 (e.g. 24.04.5 HWE); GA 6.8 is too old. Verify ABI and helper. Not separately validated. |
| Rocky Linux 9 / EL9 | RPM validated in Rocky 9 userspace (glibc 2.34). Stock Linux 5.14 is below the floor, and stock helper 3.10.2 is too old. A maintained compatible kernel or different mounting host is required. No claim for all EL9 variants. |
| Debian 12 | Bookworm is the validated Docker client userspace, not proof of native DEB compatibility. Its stock kernel and glibc 2.36 do not meet the released native DEB/FUSE requirements. |
| Debian 13 | Stock 6.12 kernel is below the floor. Candidate with a maintained newer kernel, compatible dependencies and helper; native DEB unverified. |
| Fedora, Arch, other 64-bit Linux | Check kernel, ABI and FUSE capabilities independently; no package/mount qualification for these distributions. |
| Docker on a compatible Linux host | Verified 3.5.22 amd64 client (Bookworm, libpq 18.7, libfuse/helper 3.18.3): write, fsync, read, unmount and remount SHA-256 passed. Host-visible propagation needs separate validation. |

Check [Ubuntu kernel lifecycle](https://ubuntu.com/kernel/lifecycle),
[Ubuntu 25.10 EOL](https://lists.ubuntu.com/archives/ubuntu-announce/2026-July/000325.html),
[Rocky Linux releases](https://docs.rockylinux.org/latest/releases/) and
[Debian 13 release notes](https://www.debian.org/releases/trixie/release-notes/).
A recent kernel is necessary but does not guarantee all negotiated capabilities.
Do not bypass version checks or replace system glibc.

## Pre-installation checks

```bash
cat /etc/os-release
uname -m
uname -r
getconf GNU_LIBC_VERSION
test -c /dev/fuse && echo FUSE_DEVICE_PRESENT
grep -w fuse /proc/filesystems
command -v fusermount3
fusermount3 --version
```

An administrator may inspect kernel support and load the FUSE module with
`sudo modprobe fuse` when needed. After installing, check
`ldd "$(command -v fod-rust-fuse)"` (no missing dependencies or dynamic
libfuse3) and `fod-rust-fuse --version`. In a VM/container inspect the
actual kernel and device visible to the client.

## Native packages

If you have access to native packages, put one package and `SHA256SUMS` from the same release in an empty directory. Run the matching Bash block there. The [public Docker installer](https://github.com/stachwk/fod-install) is available without native package access.

DEB (`libc6 >= 2.39`, libpq5, libgcc-s1, bash, fuse3):

```bash
(
  packages=(fod_*_amd64.deb)
  (( ${#packages[@]} == 1 )) && [[ -f "${packages[0]}" ]] || exit 1
  pkg=${packages[0]}
  awk -v file="$pkg" '$2 == file || $2 == "*" file' SHA256SUMS | sha256sum -c - || exit 1
  dpkg-deb -I "./$pkg" || exit 1
  sudo apt install "./$pkg"
)
```

RPM (EL9, generated glibc/libpq ABI dependencies, bash, fuse3):

```bash
(
  packages=(fod-*.el9.x86_64.rpm)
  (( ${#packages[@]} == 1 )) && [[ -f "${packages[0]}" ]] || exit 1
  pkg=${packages[0]}
  awk -v file="$pkg" '$2 == file || $2 == "*" file' SHA256SUMS | sha256sum -c - || exit 1
  rpm -qpR "./$pkg" || exit 1
  sudo dnf install "./$pkg"
)
```

Packages install `fod-rust-fuse`, `fod-bootstrap`, `fod-change`, `fod-indexer`,
`fod-monitor`, `mkfs.fod`, `mount.fod` and libfod. They use compatible
distribution libpq rather than Docker's private libpq 18.7. Local
configuration edits are preserved on package upgrades; inspect any new
configuration files created by the package manager.

If the OS helper is too old, use a compatible vendor package or install
verified [upstream libfuse 3.18.3](https://github.com/libfuse/libfuse/releases/tag/fuse-3.18.3)
side-by-side, for example in `/usr/local/libexec/fod/libfuse-3.18.3/`.
The administrator must validate its provenance, ownership and setuid policy;
do not copy arbitrary binaries from another distribution. Select the helper
using `FUSERMOUNT_PATH` and the FOD process `PATH`; verify its version.
Set the service environment as well as the interactive shell. If a safe helper
cannot be provided, use Docker on a compatible host. Do not enable
`allow_other` unnecessarily.

## Configuration and first mount

Configure `/etc/fod/fod_config.ini` using the [parameter reference](parameters.md).
Set the real PostgreSQL endpoint and protect credentials (e.g. root-owned 0600
file). For an existing initialized FOD database, first check:

```bash
sudo env FOD_CONFIG=/etc/fod/fod_config.ini mkfs.fod status
```

For a new database use the explicit initialization procedure in the
[Docker guide](docker-ghcr.md) with the intended FOD block size. Never
initialize or clean an existing database as part of an upgrade.
With an initialized database and an empty mount directory:

```bash
sudo mkdir -p /mnt/fod
if ! mountpoint -q /mnt/fod && [ -z "$(sudo find /mnt/fod -mindepth 1 -maxdepth 1 -print -quit)" ]; then
    sudo mount -t fod none /mnt/fod -o ini=/etc/fod/fod_config.ini
fi
findmnt --mountpoint /mnt/fod
# After closing files:
sudo umount /mnt/fod
```

Pass a side-by-side helper's path in the root process environment when needed.
Check negotiated capabilities, mount options, permissions and a write/remount
SHA-256 test using non-critical data. Follow the [upgrade guide](upgrades.md)
for existing installations.

## Docker

```bash
docker pull ghcr.io/stachwk/fod-client:3.5.28
docker run --rm --entrypoint fod-rust-fuse ghcr.io/stachwk/fod-client:3.5.28 --version
```

Mounting containers need `/dev/fuse`, `SYS_ADMIN` and a compatible
AppArmor/SELinux policy. Avoid full privileged mode as a diagnostic shortcut.
Host-visible mounts also require appropriate bind propagation (rshared).
See [Docker](docker-ghcr.md) and [security](security.md).
