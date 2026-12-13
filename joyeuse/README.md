# Joyeuse migration checks

[Two-phase plan](../docs/HYPEROS4_GKI_MIGRATION_PLAN.md)

The [hosted audit](../.github/workflows/joyeuse-hos4.yml) runs on hos4-port. Its push trigger covers that path and joyeuse/**. It uses a read-only GitHub token and a hosted runner. It does not build or publish flashable images.

The first run checks the board selector and pins REV187.config to the SHA-256 published with Gxter run 20. The report lists built-in (y), modular (m) and missing options. A missing built-in filesystem requires reviewing early modules or repacking the donor image. Never infer an installed kernel version or an encryption guarantee from this report.

Only enter sanitized, verified data in inputs.json. The digest field identifies the donor. The audit checks its format, not the ROM archive itself. See [verified donor measurements](donor/RESULTS.md). Example structure for the donor field using deliberately invalid placeholders:

    {
      "build": "<exact HyperOS 4 build ID>",
      "sha256": "<verified 64-character lowercase digest>",
      "filesystems": {
        "system": "<ext4 or erofs>",
        "system_ext": "<ext4 or erofs>",
        "product": "<ext4 or erofs>",
        "mi_ext": "<ext4 or erofs>"
      }
    }
