# TB371FC device-20261217 — TWRP read-only partition backups

Read-only dump from `<DEVICE-SERIAL>` in TWRP 3.7.1_12-0 (A slot) on 2026-12-17.

## Assets
| asset | bytes | sha256 | note |
| --- | --- | --- | --- |
| `boot_a-full-raw.img` | 100663296 | `399aab80788b79819c22a585c89070b27b264c5d6d547c33770566bb42abfcca` | full `boot_a` partition; first 31657984 B = QMP01 (`3a376b41...388e6`, also in Git `archive-20261216/images/boot-qmp01/boot-qmp01.img`) |
| `recovery_a.img` | 104857600 | `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7` | TWRP 3.7.1_12-0 recovery_a, matches historical backup |
| `vendor_a.mapper.raw` | 580661248 | `0bde7cbcd4008cdf3ae6988af084fac0df938c97cb1b37237bba28d19040a621` | full dm-4 logical partition; first 110534656 B = PNO01 (`a3e011a7...874c`) |

`dtbo_a.img` (`c1000d95...`), `vbmeta_a.img` (`5faf802f...`), `vbmeta_system_a.img` (`848f04a7...`), manifests and TWRP state text are in Git under `archive-20261216/images/device-20261217/` and `archive-20261216/manifests/device-20261217.csv`. `system_a` matches existing `images-20261216/system-media32.img` (`c1861cbf...`). No userdata `/data` or `/metadata` keys were copied.
