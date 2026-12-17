# capture 索引 · 全量文本证据如何查

`../capture-text/` 收录本机 `D:\capture` 全部顶层目录的文本类文件（脱敏后，见 `../manifests/redaction-report.txt`），
目录与文件名与原 capture 一致（顶层目录名即分类），共约 2.7 万个文件；`../manifests/capture-topdirs.csv` 给出每个顶层目录的文件数/字节数与入仓/排除统计。非文本大文件（二进制镜像、原始转储、trace 等）不入 Git，在 `../manifests/large-excluded.csv` 中逐条登记（关键目录附 SHA256），关键镜像本体见 `../images/` 与 Release 清单。

## 按题号查（2026-12-16 为主）

| 题号 | 首选证据目录（相对 capture-text/） |
| --- | --- |
| #04 QMP | `TB371FC-20261216-OpenCode/04-qmp/`（candidate-result、补丁、故障注入日志、刷后验证） |
| #MEDIA32 | `TB371FC-20261216-OpenCode/MEDIA32/`（postflash-verify、media64-*、flash-attempt 失败留档、mkfs-erofs.log） |
| #01 USB 传停 | `TB371FC-20261216-OpenCode/01-usb/` |
| #03 DWC3/ADB | `TB371FC-20261216-OpenCode/03-dwc3/` |
| #36 HDMI | `TB371FC-20261216-OpenCode/36-hdmi/` |
| #09 关机/充电 UI | `TB371FC-20261216-OpenCode/09-charger/` |
| #10 PPS/限流 | `TB371FC-20261216-OpenCode/10-charge/` |
| #48 F2FS 事件 | `TB371FC-20261216-OpenCode/device-bootloop-1216/`（bootloop-incident、pre-reboot-rescue、recovery-readonly、reboot-android） |
| #02/#05/#06/#07/#08/#18–#47 等 | `TB371FC-20261216-OpenCode/<two-digit>-<slug>/` 同名目录 + `11-17-ui-graphics/`、`19-24-media/`、`25-36-peripherals/`、`37-runtime/`、`38-46-release/` 等聚合审计目录；Gemini 复核意见在 `TB371FC-20261216-OpenCode/Gemini-Crosscheck-1216/` |
| #43/#APEX/#HALL | `TB371FC-20261216-OpenCode/43-boot/`、`APEX/`、`HALL/` |

## 按日期查（关键里程碑目录）

| 日期范围 | 目录 | 说明 |
| --- | --- | --- |
| 2026-11 下旬 | `test-079/` … `test-281-*`、`takeover-208-fb/`、`dot-182-fastboot-stability/`、`boot-206-226-header-crosscheck/` | kexec 与 ACK 首启逐轮测试（281 为原生快速持久启动收官轮） |
| 2026-12-06 ~ 12-08 | `TB371FC-20261206-*`、`TB371FC-20261207-*`（含 `TWRP-STAGED`、`CURRENT-ROLLBACK`）、`TB371FC-281-FULL-*` | 整机化与回退集 |
| 2026-12-09 ~ 12-10 | `TB371FC-20261209-A17-RC1/RC2`、`TB371FC-20261209-UNIFIED-RC1..RC6`、`TB371FC-20261209-RC6-GOLD-ROLLBACK`、`TB371FC-20261210-A17-RC4..RC9` | A17 RC 迭代与 GOLD/RC9 回退基线 |
| 2026-12-11 ~ 12-12 | `TB371FC-20261211-CODEX-A17-WIFI/`、`TB371FC-20261212-AUDIO-COLD/`、`AUDIO-VENDOR/`、`LIVE-VERIFY-01/`、`POWER-01/` | Wi-Fi/音频/电源专项 |
| 2026-12-14 ~ 12-15 | `TB371FC-20261214-AV-Lab/`、`M3/`、`SMOOTH/`、`TB371FC-20261215-P0/`（含 Night-1216-0237 Recheck 的 PNO/Kbd 基线复核）、`TB371FC-20261215-VENUS10/` | P0 长跑前夜 |
| 2026-12-16 | `TB371FC-20261216-OpenCode/`（411 文件，逐题当日成果）、`TB371FC-20261216-Gemini-Review/`（复核索引与回复留档）、`TB371FC-Shared-Progress/`（脱敏投影） | 当前态来源 |

## 清单文件说明（`../manifests/`）

- `capture-topdirs.csv`：每个 capture 顶层目录的总数/入仓文本数/排除数与字节数（查某一历史轮次是否完整看这里）。
- `large-excluded.csv`：>20MiB 的排除文件逐条登记（路径、字节数；关键目录附完整 SHA256）。其中 >95MiB 的文本日志（仅 test-173/179 的 logcat）另列入 `release-assets.csv` 上传 Release，不在 Git 内。
- `images-sha256.csv` / `release-assets.csv` / `candidates-sha256.csv`：关键镜像与候选的字节数、SHA256 与存放去向（Git 子目录或 Release 资产名）。
- `source-trees-summary.csv`：本机各 TB371FC 根目录（`D:\TB371FC`、`D:\TB371FC-release`、`D:\TB371FC-work`、`D:\capture` 等）的规模边界——这些构建/镜像仓库体积过大，只做目录级统计，不逐文件入仓；其关键产物已由 code 仓分支、capture 文本与 Release 资产覆盖。
- `exceptions.txt`：复制失败/超长路径等例外明细（无则为 none）。
- `batch3-uncommitted-3files.diff`：开发线工作树 3 个未提交文件的差异快照。

## 查找示例

- 查 QMP01 的 ABI 对比结论：`TB371FC-20261216-OpenCode/04-qmp/candidate-result.md` 第 3 节。
- 查 MEDIA32 为何走 TWRP dd 而非 fastbootd：`TB371FC-20261216-OpenCode/MEDIA32/flash-attempt*.md` + `postflash-verify.md` 第 1–2 节。
- 查 #48 首次 EIO 时间与恢复命令：`TB371FC-20261216-OpenCode/device-bootloop-1216/bootloop-incident-20261216.md` 时间线节。
- 查某历史 test 轮次的 logcat（>95MiB 的在 Release）：先在 `capture-topdirs.csv` 定位目录，再看 Release 资产清单的 `test-179*logcat*` 条目。
