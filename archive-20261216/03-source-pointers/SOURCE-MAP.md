# 源码地图 · 本仓哪里放什么

本仓 = `TB371FC-Kernel-Evolution` 全分支镜像（根目录原样）+ `archive-20261216/` 规整层。
下表路径均为仓库相对路径；分支以 `exp/a17-qpr2-batch3`（`06eacc849`，当前 A17 开发线）为主要阅读基线，其余分支保留完整历史（`exp/native-display-6.18`、`collab/*`、`local/*`、远端镜像分支等共 51+）。

| 路径 | 内容（批量3分支计） | 读法 |
| --- | --- | --- |
| `aosp17/device/lenovo/tb371fc/` | 设备配置、sepolicy、产品 makefile（249 文件含 kernel 子树） | A17 设备侧入口；注意该工作树有 3 个未提交文件（见归档 manifests 差异） |
| `aosp17/kernel/` | power / early-ufs / bootctrl / cpustats / perfetto / config-audit 等（130 文件） | 各子系统补丁与 `build-*.sh` 在子目录内 |
| `aosp17/vendor/`、`aosp17/patches/` | vendor 配置与 A17 补丁（13 / 11 文件） | 与 `patches/` 互补，按题号查 |
| `patches/ack-61865/` | ACK 6.18.65 基础补丁 0001–0016 | 内核重建按序应用（见 BUILD-BASELINE） |
| `patches/display/` `touch/` `peripherals/` `platform/` `sensors/` `tb371fc/` `kernel/` `diagnostic/` `recovery/` `prototype/` | 显示/触控（NT36523/NT36532 移植）/外设/平台/传感器（hexagonrpcd）/音频 QS 组/诊断等 | 每目录 README 或文件头说明适用基线 |
| `configs/` | 17 个 config/cmdline/sha256 文件 | 主配置 `tb371fc-ack61865-planA-full.config` |
| `docs/PORTING/` | 134 篇过程文档（00 执行计划 … 84 UFS 稳定性审计 + A17/TEST/ACK 专题） | 升级时间线的权威出处，索引见 `../01-upgrade-process/UPGRADE-TIMELINE.md` |
| `evidence/` | android / build / dtb / audio / los23 等实测证据（1200+ 文件） | 与 `archive-20261216/capture-text/` 互补，两处均保留 |
| `host-work/` | session-helpers / outputs / outputs-raw / scripts / board-reference | 历史会话脚本与原始输出 |
| `tools/ack-workflow/`、`tools/camera/` 等 | 构建与诊断工具链（254+ 文件） | 打包/验证脚本入口 |
| `scripts/` | los23 打包与 super/vbmeta 生成等 | 见 BUILD-BASELINE |
| `private-blobs/firmware/` | 143 个厂商固件文件 | `SHA256SUMS.txt` 为完整性依据；缺固件无法点亮显示/音频/无线 |
| `manifests/` | `android16-6.12.lock.xml`（50 项目锁定） | repo sync 输入 |
| `env/` | WSL/A16 开发环境、open-HAL 6.18 playbook、提示词与板级参考 | 环境搭建以此为准 |
| 根目录 `README.md`、`ACK-KNOWLEDGE.md`、`AGENTS.md`、各 `HANDOFF-2026-12-*.md` | 项目总述、ACK 知识库、协作规范、阶段交接 | 新读者先读 `ACK-KNOWLEDGE.md` 第 1 节与最新 HANDOFF |

## 分支速览（复现时只认带锁定提交的分支）

- `exp/a17-qpr2-batch3` @ `06eacc849`：当前 A17 态（#MEDIA32 提交在此）。
- `exp/native-display-6.18` @ `9ae8564`：6.18 原生显示线（固件 blob 入仓提交在此）。
- `collab/*`、`local/*`：私有协作线（camera-native、integrated-qs、qs-standalone、tb371fc-sync-20261206/07 等），历史完整保留。
- 远端镜像分支（`origin/*`）：`main`、`codex/*`、`collab/integrate-618-batch*`、`exp/*`、`research/freeze-*`、`audit/r5-618-compat-20261212`、`release/6.18-preview-v1` 等，全部导入本仓，浏览时按提交信息溯源。

## 归档层与源码层的关系

`archive-20261216/` 不移动、不重命名源码层任何文件，只做索引与快照：
`02-project-docs/` 为台账脱敏快照，`capture-text/` 为 capture 全量文本（脱敏），
`manifests/` 为清单与差异，`00/01` 为新写的梳理文档。源码层出问题时以分支提交为准，
归档层出入以 `manifests/redaction-report.txt` 与例外清单为准。
