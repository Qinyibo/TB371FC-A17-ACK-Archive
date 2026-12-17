# TB371FC · Android 17 / ACK 6.18.65 可复现归档（2026-12-16）

本仓库是 TB371FC（Lenovo，小新 Pad Pro 12.7 / SM8250 / spinel）从原厂系统升级到
**ACK 6.18.65 内核 + AOSP 17 QPR2** 的完整可复现归档：源码全分支镜像在本仓库根目录
（`aosp17/`、`patches/`、`configs/`、`docs/PORTING/`、`evidence/`、`host-work/`、
`tools/`、`scripts/`、`private-blobs/` 等原样保留），`archive-20261216/` 为本次新增的
规整层：当前已验状态、复现步骤、升级时间线、台账快照、全量文本证据、候选与镜像清单。

## 先读哪五篇（按顺序）

1. `00-current-state/CURRENT-VERIFIED-STATE.md` — 当前已验组合（QMP01 + PNO01 + MEDIA32）一页纸：哈希、大小、验证结论、回退资产、未刷写候选。
2. `00-current-state/REPRODUCE-STEP-BY-STEP.md` — 复现路径：A 路线字节级恢复（Release 资产 + Git 镜像）；B 路线从源码重建（上游锁定、补丁顺序、内核构建、boot 重打包、system EROFS 手术、ABI 核对）。
3. `01-upgrade-process/UPGRADE-TIMELINE.md` — 从原厂 ColorOS 基线、kexec 探索、ACK 6.18 原生 UFS 启动、A16 整机化到 A17 RC 迭代与逐题修复的完整时间线（含 #48 F2FS 事件与恢复）。
4. `01-upgrade-process/FLASH-AND-ROLLBACK.md` — A 槽门禁、每种镜像的实际刷写记录（fastboot / TWRP dd）、失败尝试留档与精确回退命令。
5. `03-source-pointers/SOURCE-MAP.md` — 源码在本仓各分支/目录中的位置地图。

## 目录地图

| 路径 | 内容 |
| --- | --- |
| `00-current-state/` | 当前状态、复现步骤 |
| `01-upgrade-process/` | 时间线、源码锁定、构建基线、刷写回退 |
| `02-project-docs/` | TB371FC-Project 台账脱敏快照（MASTER/V3.8/VISION/TASKS/ISSUES/CURRENT/HANDOFF/DECISIONS/GEMINI/hub.py/test_hub.py + HISTORY 逐条事件） |
| `03-source-pointers/` | 源码地图（仓库根目录各分支即源码本体） |
| `04-capture-index/` | capture 文本索引：按题号/日期查找、清单说明 |
| `capture-text/` | `D:\capture` 全量文本类证据原样保留（脱敏后），顶层目录名与原 capture 一致 |
| `candidates-20261216/` | 2026-12-16 隔离候选二进制（.ko/.so/.candidate），均标注未刷写 |
| `images/` | <100MiB 关键镜像（boot-qmp01、boot-lpm02、TWRP staged dtbo_a） |
| `manifests/` | CSV 清单：capture 目录统计、关键镜像 SHA256、Release 资产、排除大文件、候选 SHA256、源码根目录统计、未提交差异、脱敏报告 |
| `RELEASE-ASSETS.md` | GitHub Release 资产清单（>100MiB 镜像与超大日志，含 SHA256） |

仓库根目录其余部分是 `TB371FC-Kernel-Evolution` 源码仓全分支镜像（51+ 分支，含
`exp/a17-qpr2-batch3` 当前开发线、`exp/native-display-6.18`、`collab/*`、`local/*`、
`origin/*` 历史线），全部开发文档在 `docs/PORTING/`（00–84 及 A17 专题），补丁在
`patches/`，配置在 `configs/`，固件在 `private-blobs/firmware/`（含 `SHA256SUMS.txt`）。

## 复现当前状态最短路径

1. 在本仓 GitHub Release `images-20261216` 下载 `vendor-pno01.img`、`system-media32.img`
   （及回退 `system-rc9.raw`）；Git 内已有 `images/boot-qmp01/boot-qmp01.img`。
2. 按 `manifests/images-sha256.csv` 与 `manifests/release-assets.csv` 逐个核 SHA256。
3. 按 `01-upgrade-process/FLASH-AND-ROLLBACK.md` 仅对 A 槽刷 boot_a/vendor_a/system_a，
   保留回退镜像，禁止动 B 槽/bootloader/GPT/misc/用户数据。
4. 按 `00-current-state/CURRENT-VERIFIED-STATE.md` 的验证清单逐项核对
   （boot_completed、模块 Live、mediaserver64、双路 ADB、/data CP 状态、ioerr 基线）。

## 脱敏规则（本归档的强制边界）

原始证据在本机保留原样；入仓副本统一脱敏：设备序列号、局域网 IP、MAC 地址、
主机用户名路径、邮箱、形如令牌/密钥的长字符串一律替换为占位符
（`<DEVICE-SERIAL>`、`<LAN-IP>`、`<MAC>`、`<HOST-HOME>`、`<REDACTED-SECRET>` 等）。
脱敏计数与涉及文件见 `manifests/redaction-report.txt`。机密、私钥或令牌原文从不入仓；
如扫描发现，按策略拒绝推送并先行清理。

## 重要边界（继承项目规则）

- 仅 A 槽、仅 `boot_a`/`vendor_a`/`system_a` 按记录分开刷写；`dtbo`、B 槽、
  bootloader、整盘 super、misc、GPT、用户数据不在本归档授权内。
- SMB1396 充电泵保持 `enable=0`；带坞视频/合盖/息屏等需现场安全条件，见题号状态。
- 隔离候选（#01/#03/#09/#10/#36/#47 等）哈希见 `00-current-state` 与 `manifests/candidates-sha256.csv`，
  未刷写前不得冒充当前状态；`exp/a17-qpr2-batch3` 工作树另有 3 个未提交文件，
  其差异快照在 `manifests/batch3-uncommitted-3files.diff`。
