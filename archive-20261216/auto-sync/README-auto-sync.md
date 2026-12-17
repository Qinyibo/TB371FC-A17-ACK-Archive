# 2026-12-17 增量同步更正

每轮只在内容变化时新增提交。归档仅推送一次，不改写已发布提交。失败时保留本地提交，下一轮仍尝试快进同步。运行日志存放在归档仓本地 .git/tb371fc-sync.log，旧 manifests/sync-log.md 只保留历史。台账事件、在途任务、设备和锁上传有限字段的脱敏摘要，不要从云盘复制回本地覆盖真实状态。

# 自动同步（GitHub 双仓）说明

主机制：**Windows 计划任务每 15 分钟 + 开机时各运行一轮** `sync_archive.py`，人工收尾只做核验与补跑。脚本只使用 Python 标准库；同步状态（增量基线）保存在归档仓 `.git/tb371fc-sync-state.json`（仅本机、不入仓），运行留痕写 `../.git/tb371fc-sync.log`（入仓）。

## 同步源 → 归档仓映射

| 同步源 | 归档位置 | 方式 |
| --- | --- | --- |
| `D:\TB371FC-Project\`（含 `HISTORY\`） | `archive-20261216/project/` | 文本脱敏复制（增量） |
| `D:\capture\` 全部顶层目录文本类文件 | `archive-20261216/capture-text/<原顶层目录>/…` | 文本脱敏复制（增量，含 UTF-16 日志编码保持）；>95MiB 文本不入 Git，登记 `release-assets.csv` 与 `release-queue.csv` |
| `TB371FC-20261216-OpenCode` 的 `.ko/.so/.candidate` | `archive-20261216/candidates-20261216/` | 二进制原样复制（增量） |
| 关键镜像（QMP01/LPM02/KB01/TWRP dtbo） | `archive-20261216/images/` | 二进制复制 + `images-sha256.csv` 刷新 |
| 全部工作树未提交改动 | `manifests/worktree-diffs/*.diff` | 每轮刷新快照（脱敏），不污染开发分支 |
| 清单 | `manifests/capture-topdirs.csv`、`release-assets.csv`、`release-queue.csv`、`candidates-sha256.csv`、`images-sha256.csv` | 每轮重算并随提交入仓 |

推送：归档仓（`github-archive` → `Qinyibo/TB371FC-A17-ACK-Archive-20261216`）的 `exp/a17-qpr2-batch3` 分支自动提交并推送；源码仓中央克隆 `D:\TB371FC-Kernel-Evolution` 执行 `git push origin --all`（仅快进可达范围，非快进被拒绝即记录错误、绝不 force）。源删除会同步删除归档副本并在日志留痕；推送/上传失败保留本地提交，下一周期重试。

Release 上传默认不在定时任务里执行（避免多 GB 突发上传）：大文件先登记 `release-queue.csv`；需要补传时人工运行 `python sync_archive.py --upload-releases`（核心资产规格见脚本 `RELEASE_SPECS`，已存在资产自动跳过）。

## 安装 / 卸载计划任务（机主执行一次）

```powershell
# 安装（每15分钟 + 开机）
powershell -ExecutionPolicy Bypass -File .\install-schedule.ps1

# 手工补跑一轮
python -B -X utf8 .\sync_archive.py

# 只看计划不写入
python -B -X utf8 .\sync_archive.py --dry-run

# 卸载
schtasks /Delete /TN "TB371FC-GitHub-AutoSync" /F
```

`install-schedule.ps1` 以当前用户身份注册任务 `TB371FC-GitHub-AutoSync`，命令为本目录脚本的完整路径（按脚本所在克隆位置自动解析）。

## 不漏信息的判定口径

- 状态跟踪键为「相对路径 + 大小 + mtime_ns」，变化即重新脱敏复制并重算哈希；二进制大文件变化即重算 SHA256 登记。
- 删除源文件 → 归档副本同步删除并写同步日志；超限文件 → 清单必登记；工作树未提交改动 → 每轮差异快照必刷新。
- 例外与错误写入 `sync-log.md` 与任务输出；脚本单实例锁防并发。
- 边界（诚实声明）：WSL 内部的上游大树（数十 GB）不做文件级同步，靠锁定清单复现；`D:\TB371FC-release`、`D:\TB371FC-work` 等构建巨树只做目录级清单（`source-trees-summary.csv`，首次全量时生成），其**关键产物**已由分支、capture 文本、candidates 与 Release 资产覆盖。任何新大镜像先入 `release-queue.csv`，补传前以清单为准查找。
