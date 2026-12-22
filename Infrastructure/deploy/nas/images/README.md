# Offline image bundle

Build/pull all runtime images on the PC, then export:

```powershell
pwsh -File ..\scripts\export_image_bundle.ps1 -Version p1
```

Upload this directory (`.tar`, `.sha256`, `images-manifest.json`) to
`/volume1/AITutor/deploy/images/` on the NAS, then run:

```bash
bash /volume1/AITutor/deploy/scripts/load_image_bundle.sh /volume1/AITutor/deploy/images
```

The NAS never runs `docker pull` or `docker build`; all services use
`pull_policy: never` and images must already exist locally.
