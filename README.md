# TB371FC A17 ACK Archive

Android 17 QPR2 + ACK 6.18.65 开发过程的脱敏文档、证据与清单归档。

- 源码仓：[TB371FC-Kernel-6.18](https://github.com/Qinyibo/TB371FC-Kernel-6.18)
- 本仓库内容位于 `archive-20261216/`：
  - `00-current-state/`：当前已验镜像哈希与复现步骤
  - `01-upgrade-process/`：升级时间线、源码锁定、构建基线、刷写与回退记录
  - `02-project-docs/`：脱敏后的项目台账快照（MASTER、V3.8、TASKS、ISSUES、HISTORY 等）
  - `03-source-pointers/`：源码地图与 49 分支族谱（`BRANCH-MAP-20261217.md`）
  - `04-capture-index/`：按题号/日期查找证据的索引
  - `capture-text/`：2026-12-16 前后全量文本证据（设备序列号、主机路径、局域网地址等已替换为占位符）
  - `manifests/`：镜像/候选/Release 资产哈希、排除大文件清单、分支工作树差异快照等
  - `README.md`、`RELEASE-ASSETS.md`：归档总览与资产清单

## 已剥离内容

原厂闭源固件、设备分区镜像（`images/`）、预编译候选二进制（`candidates-20261216/`）及截图/二进制测试附件不在本公开仓内；被排除文件的路径、大小和 SHA256 记录在各目录的 `EXCLUDED-BINARY-ASSETS.csv` 与相关 `manifests/*.csv` 中。请使用你自己合法持有的设备/固件。

## 当前状态与已知问题

主要未闭环问题见源码仓 [`KNOWN-ISSUES.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/main/KNOWN-ISSUES.md) 及 `02-project-docs/ISSUES.md`。最严重的是运行一段时间后偶发 F2FS `CP: Error` 导致 `/data` 写入 EIO、Zygote 崩溃循环（`#48`），目前仍在定位中。

## 声明

本项目与 Lenovo、Qualcomm、Google 无关联；所有第三方固件、驱动、商标归各自权利人所有。无任何明示或暗示担保，刷机风险自负。
