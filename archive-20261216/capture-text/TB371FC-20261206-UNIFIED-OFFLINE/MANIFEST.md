# TB371FC 统一离线构建候选清单（2026-12-06）

**状态：`OFFLINE_ONLY / NO_DEVICE_TEST / NO-CODEC2-TRANSITIONAL`（未刷机、未连接平板、未作实机验收）。**

## 1. 产物总览与边界

| 文件 / 目录 | 说明 | 验证状态（主机离线） |
| :--- | :--- | :--- |
| `boot_a-144hz-OFFLINE-NOT-VALIDATED.img` | 144 Hz ACK `6.18.65` boot v2 镜像（`100,663,296` B）：包含全新 `Image.gz` (`92cbb76e...`)、已刷新 23 个 in-tree 模块（含 144 Hz `panel-novatek-nt36523.ko` `e6be14fa...`）+ 3 个已校验 OOT 模块的 ramdisk，以及 `unified-board.dtb` | `ANDROID!` v2、`bootid` SHA-1、kernel `6.18.65-tb371fc-android16-firststage`、全部 26 ramdisk `.ko` `Module.symvers` CRC (`missing=0, crc_mismatch=0`)、`fdtoverlay` 回读通过 |
| `dtbo_a.img` | 来自 `094330` 基线的 14 项 DTBO 表（entry-2 验证可无报错叠加到 `unified-board.dtb`） | `fdtoverlay` + `fdtget /chosen tb371fc,dtbo-control == entry-2` 回读通过 |
| `unified-board.dtb` | 来自 `TB371FC-20261206-UFS-BOARD-OFFLINE/work/board-ufs.dtb`；经 `diff` 确认严格包含 V10 `board.dtb` 全量启用节点（`tfa98xx@34..37`, `camss@ac6a000`, `cci@ac4f000`），并额外包含 `fstab`、手写笔、POGO `keyboard@60`、`slpi`/`venus`/`adsp`、`ldo1`/`8`/`10` | `fdtoverlay`（含 `ordinary-boot.dtbo` 与独立 Goodix DTBO）通过；`audit/BOARD-DTB-DIFF.txt` 已留档 |
| `vendor-ufs-NO-CODEC2-TRANSITIONAL.raw` | 过渡态 UFS `vendor` EROFS 镜像（`514,031,616` B），基于 `vendor-stage1-tree`（保留 FBE non-formattable `fstab`、V10 QS `audio.primary.kona.so` + `tfa98xx_QS.cnt`、ADSP/SLPI/Venus 固件、`adspr.jsn` 等保护域清单、SDK 36 soft `keymint-service`、`tb371fc-no-fingerprint.xml`） | `fsck.erofs --extract --preserve` 与 EROFS `dump.erofs`/`mount` 回读确认 SELinux xattr（`u:object_r:vendor_configs_file:s0` 等）与核心文件哈希完整；未包含协作端 Codec2 用户态二进制 |
| `venus-inputs/` | `9` 份全新 144 Hz `Module.symvers` 对齐的 Venus/V4L2 `.ko` + `11` 份 `venus.*` 固件 + `modules.load` + `SHA256SUMS` | 全部 9 `.ko` CRC 检验 `missing=0, crc_mismatch=0`；`sha256sum -c` 通过 |
| `extras/power-modules/` | `tb371fc_charge_report.ko`、`tb371fc_smb5_ro_extended.ko`（基于 144 Hz 内核重编，按需 `insmod`，不自动加载） | 全部 2 `.ko` CRC 检验 `missing=0, crc_mismatch=0` |
| `codec2/` | `codec2-tb371fc-pinned-rebuild.patch`、`build-codec2-soong.sh`（锁定 `eb594b7f46997c7d5f3fe8bf36011b507b0746dc`）、`CODEC2-AUDIT.md` | `/var/tmp/tb371fc-codec2-patched.KVygVX` 与补丁字节一致；本机无协作预编译包与 Soong 构建树 |
| `audit/` | `ramdisk-module-audit.txt`（共 53 个 `.ko` 全量 CRC 报告）、`BOARD-DTB-DIFF.txt`、`vendor-mkfs.log`、`vendor-fsck.log` | — |

## 2. 已确认合入内核补丁清单（`/var/tmp/tb371fc-sync-144-build.RAvEDW`）

- 继承基线 `8cd66fc`（`/var/tmp/tb371fc-sync-build.VZASUN`）+ `0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch` + `0011-drm-msm-dsi-set-tb371fc-panel-refresh-rate.patch`
- 逆向补丁检查已核实包含：`0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch` 与 `0013-usb-dwc3-keep-awake-while-gadget-connected.patch`
- 与基线内核符号 ABI 对比：`common=21640 crc_changed=0`

## 3. 遗留未通过项 / 实机前置门禁

1. **Codec2 硬解未打通（过渡镜像标记 `NO-CODEC2-TRANSITIONAL`）**：需从协作端获取对应 Android 16 二进制或于 AOSP 16 Soong 环境运行 `codec2/build-codec2-soong.sh` 后，使用 `REQUIRE_VERIFIED_C2=1` 重打 `vendor-ufs.raw`。
2. **USB Host 息屏、`wlan0`、`adsp`/`slpi`/`hexagonrpcd`、四扬、144/120/60 Hz 切频、冷启动触控回归**：均为线下合包结果，需待机器充完电后按 `TB371FC-SYNC-2026-12-06.md` 顺序实机验收。
3. **完整性校验**：在目录内执行 `sha256sum -c SHA256SUMS`。
