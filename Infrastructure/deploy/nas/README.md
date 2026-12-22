# AITutor NAS deployment assets (P1)

This directory contains the multi-container deployment assets for the NAS.
It is intentionally **image-only**: images are built/pulled on the PC,
exported as offline tar files with SHA256, uploaded to the NAS, and loaded
with `docker load`. The NAS does not run `docker build` or `docker pull`.

## Stack identity

- Compose project / stack name: `aitutor`
- Container names: `Aitutor-gateway`, `Aitutor-core`, `Aitutor-deeptutor`,
  `Aitutor-runner-admin`, `Aitutor-runner-jojo`, `Aitutor-postgres`,
  `Aitutor-minio`, `Aitutor-redis`
- All containers carry labels `aitutor.stack=aitutor` and
  `aitutor.component=<component>`.

## P1 validation only

`docker-compose.yml` has no `build:` sections and all services use
`pull_policy: never`. The `runner-*` services are per-user; each mounts only
that user's workspace. `DEEPTUTOR_SANDBOX_RUNNER_URLS` maps the two current
server-verified user IDs to their dedicated runners; unknown/anonymous users
fail closed in DeepTutor.

Before starting, create `/volume1/AITutor/deploy/env/aitutor.env` from
`env.example`, set mode 600, and fill every `CHANGE_ME`.
`AITUTORS_INTERNAL_TOKEN` is mandatory and must match in core and deeptutor.

The compose asset is still P1 work: image Dockerfiles/build scripts and the
real NAS UID/permission/cross-user test remain to be completed before P2.

DeepTutor uses a NAS-specific multistage Dockerfile at `deeptutor/Dockerfile`
(`frontend-builder` / `python-builder` / `runtime`). It keeps
`WORKDIR=/app/DeepTutor`, `DEEPTUTOR_HOME=/app/DeepTutor`, and data at
`/app/DeepTutor/data`. LibreOffice, ffmpeg and CJK fonts remain in the main
image because DeepTutor calls them directly for office preview and media
transcription; they are not moved into the runner. Build caches (npm/pip)
are mounted through BuildKit.

## Preflight

```bash
python3 scripts/check_env.py /volume1/AITutor/deploy/env/aitutor.env
```

The script rejects placeholders and missing security-critical values,
including `AITUTORS_INTERNAL_TOKEN`, and never prints secret values.

Offline images: see `images/README.md`; `scripts/export_image_bundle.ps1`
exports PC-built images, and `scripts/load_image_bundle.sh` verifies SHA256
and loads them on the NAS. Dockerfiles for the custom images are still to be
added before the P1 image-build deliverable is complete.
