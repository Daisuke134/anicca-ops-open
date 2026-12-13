# Garage + rclone binary store setup (Epic #1985, Issue #1986)

The bridge code is `team/scripts/artifact_store.py`. It uploads a file to a self-hosted S3
store through rclone and reads the SHA-256 back, so a manifest entry counts as present only
when the bytes are retrievable. This runbook provisions the live store the bridge points at.
Every step is run by an agent. No human step.

## What is decided

- Store: Garage (self-hosted S3, AGPL-3.0). Chosen over R2 (postpaid metering conflicts with
  the no-auto-reload rule), Git LFS (repo bloat), and GitHub Releases (no content-addressed
  readback). Full reasoning: `files/binary-store-decision-2026-12-13.md`.
- Client: rclone (MIT). Installed 2026-12-13 at `~/.local/bin/rclone`, v1.76.1.
- Layout: `<remote>:<bucket>/blobs/<sha256[:2]>/<sha256><ext>`.

## 1. Install Garage (persistent service host only)

Garage runs as a long-lived service, so this step belongs to the rail that owns persistent
box services (`docs/briefs` style box cron owner), not a scratch worktree.

```bash
# grab the release matching uname -m (amd64 shown); verify against the published checksum
mkdir -p ~/.local/bin ~/.config/garage
cd /tmp && curl -sSL -o garage.tgz \
  https://garagehq.deuxfleurs.fr/_releases/v1.0.1/x86_64-unknown-linux-musl/garage
install -m755 garage ~/.local/bin/garage
```

`~/.config/garage/garage.toml` (secrets come from the store, never inline in git):

```toml
metadata_dir = "/var/lib/garage/meta"
data_dir     = "/var/lib/garage/data"
db_engine    = "lmdb"
replication_factor = 1
rpc_bind_addr = "[::]:3901"
s3_region = "garage"
[s3_api]
s3_region = "garage"
api_bind_addr = "127.0.0.1:3900"
```

Start it, assign a layout, then mint one key and bucket:

```bash
garage -c ~/.config/garage/garage.toml server &        # supervise via the box cron/unit
NODE=$(garage -c ~/.config/garage/garage.toml status | awk '/ID/{print $3; exit}')
garage -c ~/.config/garage/garage.toml layout assign "$NODE" -z local -c 1G
garage -c ~/.config/garage/garage.toml layout apply --version 1
garage -c ~/.config/garage/garage.toml key create rclone
garage -c ~/.config/garage/garage.toml bucket create anicca-artifacts
garage -c ~/.config/garage/garage.toml bucket allow anicca-artifacts --read --write --key rclone
```

Copy the key id and secret into the credential store (values on stdin, never printed):

```bash
python3 team/scripts/secret.py set garage access_key_id - < <(garage ... key info rclone | ...)
python3 team/scripts/secret.py set garage secret_access_key - < ...
```

## 2. Configure the rclone remote

```bash
AK=$(python3 team/scripts/secret.py get garage access_key_id)
SK=$(python3 team/scripts/secret.py get garage secret_access_key)
rclone config create garage s3 provider=Other \
  endpoint=http://127.0.0.1:3900 region=garage \
  access_key_id="$AK" secret_access_key="$SK" force_path_style=true
unset AK SK
```

## 3. Prove it

```bash
# bridge end to end (local remote, no config needed)
python3 team/scripts/artifact_store.py selftest          # -> SELFTEST PASS

# one real round trip against the live Garage remote
head -c 1000 /dev/urandom > /tmp/probe.bin
python3 team/scripts/artifact_store.py upload --file /tmp/probe.bin --ext .bin
python3 -m pytest team/scripts/test_artifact_store.py -q  # 7 passed
```

## 4. Publish large creatives through the bridge

```bash
python3 team/scripts/artifact_publish.py \
  --repo <anicca-ops clone> --manifest-id 2026-12-14-scheduled-creatives \
  --store garage --copy-under-mb 5 \
  --item H-60=/path/h60-video.mp4 --item H-61=/path/h61-video.mp4
```

`--store garage` uploads files over `--copy-under-mb` and records `storage="garage"` with the
readback target in `store_path` (not `blob_path`, because a garage object is not a git blob).
If rclone is missing, or the readback SHA-256 differs, the command exits 3 and the manifest
does not claim the file is stored.

## Verified on this box (2026-12-13, Issue #1997)

- `garage v1.0.1` installed and run as a live single-node server (S3 API `127.0.0.1:3900`),
  layout applied with 1 GiB on the local zone; `garage status` reports a HEALTHY node.
- `rclone v1.76.1` remote `garage` connected over the S3 API; `rclone lsd garage:` lists the
  `anicca-artifacts` bucket.
- **Root cause found and fixed:** Garage's S3 API does not expose a server-side SHA-256, so
  `rclone hashsum sha256 <object>` fails with "hash type not supported". The original bridge
  readback used only `hashsum`, so every real Garage upload read as a readback failure even
  though the bytes were stored. `artifact_store.remote_sha256` now falls back to a real
  content readback (`rclone cat --error-on-no-transfer` streamed through SHA-256). A wrong
  SHA and a missing object both still exit 3 (fail-closed).
- End-to-end proof: `marketing/demo-videos/anicca-intro-87s.mp4` (11,933,112 B, sha
  `9e72e955…d981c`) uploaded to the live store, independent `verify` read the same sha back,
  and `artifact_publish.py --store garage` recorded `storage="garage"` + `store_path` in
  `artifacts/manifests/2026-12-13-garage-store-proof.json`.
- H-60/H-61 remain not-stored: their recorded bytes (sha `1701518b…`, `cd2960c9…`) are absent
  from this box and never entered git, so `verify` exits 3. When the bytes are recovered, run
  `artifact_publish.py --store garage --item H-60=<path> --item H-61=<path>`; a re-render will
  not reproduce the recorded SHA-256.
