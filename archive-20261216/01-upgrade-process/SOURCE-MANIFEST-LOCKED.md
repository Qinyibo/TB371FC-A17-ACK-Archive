# 源码锁定清单 · 上游与本仓输入

原则：只认本表锁定提交；上游内核/AOSP 公开树不整仓入仓（数十 GB 且可由下列清单/清单文件重建），本仓保存全部自研补丁、配置、设备树与脚本。

## 公开上游（2026-11-20 远端引用核对，`docs/PORTING/02-SOURCE-MANIFEST.md`）

| 来源 | 引用 | Git commit | 用途 |
| --- | --- | --- | --- |
| TB371FC Linux 6.12（oproskyrin） | main | `d157b92721fbeeab823f56a677b3593babf3ae6` | 同型号 DTS/驱动/R226/R241 参考 |
| Dagu mainline | main | `b18d4a1cd7abc8ad3a62ca3220c175da2d0172a7` | SM8250/DPU/DSI/供电 |
| Liuqin xiaomipad-6pro | main | `24d5ccd89d46240e385611d8b81b07d96e849477` | NT36532/背光/触控变体 |
| MatePad 11 dby-w09 | main | `116cb1fe06110543ce03217e8bd8f35c12ca89c3` | SM8250 音频/USB/多媒体 |
| TB371FC 4.19（smith-dog） | main | `c3df39c507c11eebb124224bd34e3ab701b6d1f3` | 厂商驱动/配置参考 |
| TB371FC 4.19 辅助（bampudding） | main | `b1d4656796d72d75b0daf716d15e8ecfd671c3e0` | KGSL/图形/配置差异 |
| Linux Stable | v6.18.64 | `fd7cfd39c88596fec816639ad83cbf3e9d316372` | 6.18 硬件线 |
| AOSP ACK 16 `kernel/common` | android16-6.12 | `14d40582269013a9bc6df12b2479da18f27e3d33` | Android 16 构建输入（50 项目锁定见 `manifests/android16-6.12.lock.xml`） |
| AOSP ACK 17 `kernel/common` | android17-6.18 | `2f7358ff0815e14b5f83bbdd3b61df98289930fe` | Android 17 组合候选 |

## ACK 6.18.65 实际构建输入（`ACK-KNOWLEDGE.md` 第 1 节）

| 项 | 值 |
| --- | --- |
| 内核源码目录（历史构建机） | `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a` |
| 工具链 | `/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin`（Android clang/LLVM 22.0.2，r596125） |
| 环境变量 | `ARCH=arm64 LLVM=1 LLVM_IAS=1` |
| 内核版本串 | `6.18.65-tb371fc-android16-firststage` |
| Repo 锁定文件 | `manifests/android16-6.12.lock.xml`（superproject `545c7390e968b1beb701b0a0371c898d116410c3` 等 50 项目） |

官方兼容矩阵依据：AOSP Android Common Kernel compatibility matrix（见 `docs/PORTING/04-ANDROID-KERNEL-DECISION.md`）。

## 本仓输入（随分支 checkout 即得，无需另行下载）

- 补丁：`patches/ack-61865/`（0001–0016 系列，含 memfd/ashmem shim、WDT、NT36523 面板/触控、SPMI PMIC、蓝牙 netns、Venus dmabuf、DWC3 保活、PM8150B PPS 同步、PS5169 复位 GPIO）、`patches/display/`、`patches/touch/`（Novatek SPI 移植）、`patches/peripherals/`、`patches/platform/`、`patches/sensors/`（hexagonrpcd）、`patches/tb371fc/`、`patches/diagnostic/`、`patches/kernel/`、`patches/recovery/`、`patches/prototype/`；A17 侧 `aosp17/kernel/`（power/early-ufs/bootctrl/cpustats/perfetto/config-audit 等子目录含各自补丁与构建脚本）、`aosp17/patches/`、`aosp17/device/`（249 文件）、`aosp17/vendor/`（13 文件）。
- 配置：`configs/` 共 17 个（`tb371fc-ack61865-planA-full.config` 为 6.18.65 主配置，另有 test121b/test123/test128、tianma-144hz 及 linux618 系列 audio/display-touch/diagnostic/kexec-early/m2-modules/pcie-wlan/unattended/native-display/ufs-early、android16-mainline，含 2 个 sha256 清单）。
- 固件：`private-blobs/firmware/` 143 文件（Adreno a650、IPA、Novatek 触控、QCA6390、SM8250 ADSP/CDSP/SLPI/Venus、TFA98xx 等），完整性以 `private-blobs/SHA256SUMS.txt` 为准。
- 脚本与工具：`scripts/`（含 `scripts/los23/native/pack-ack618-ufs-cloud.sh`、`scripts/los23/host/make_super_and_vbmeta.py`）、`tools/ack-workflow/`（254 文件）、`host-work/`（session-helpers/outputs/scripts/board-reference）。
- 文档：`docs/PORTING/` 134 篇为过程权威记录（清单见 `../03-source-pointers/SOURCE-MAP.md`）。

## 旧私有仓只读核对（历史参考）

`baseline-r108` @ `ce77dff2d8c71667e0dad4e5bef5656c88d16842`、`evidence/20261119-originos-k0` @ `997084b42e5bce5e4d46d307f1255d6761fce9b8`、`experiment/bp009-mglru-419-abi` @ `a54d3f62a236acdc8e4c9e35b6bc601061948577`、`modernization/dev` @ `25e50b9c42601ae42d0e8e7cc6669d91274a3ba3`（详见 `docs/PORTING/02-SOURCE-MANIFEST.md` 第 2 节；旧仓不属于当前部署路径）。

## 不入仓的上游规模说明

完整 AOSP 17 QPR2 树与 ACK 内核树在 WSL 构建机上为数十至上百 GB，本归档以
`manifests/*.lock.xml` + 上表提交 + RC 系列构建日志（`capture-text/TB371FC-20261209-A17-RC*/`）锁定复现输入，
不把公开上游副本重复存入本仓；`manifests/source-trees-summary.csv` 记录各本地根目录的规模边界。
