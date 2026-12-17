# 复现步骤 · 从零到当前已验状态

两条路径互补：A 路线最快且字节级一致（推荐先走通）；B 路线从源码重建，证明每个镜像确实可由本仓输入复编。两条路线共用同一套验证清单（`CURRENT-VERIFIED-STATE.md`）与刷写门禁（`../01-upgrade-process/FLASH-AND-ROLLBACK.md`）。带 `<DEVICE-SERIAL>` 处为已脱敏的本机序列号，请替换为你的设备序列号。

## 路线 A：字节级恢复（不编译）

前置：与目标机同型号、A 槽、已解锁；刷写前保留回退镜像并核对供电与双路 ADB 身份。

1. 下载资产：本仓 Release `images-20261216` 的 `vendor-pno01.img`、`system-media32.img`、`system-rc9.raw`（回退）、`boot_a-twrp-staged.img`；Git 内取 `../images/boot-qmp01/boot-qmp01.img` 与回退基线 `boot-kb01.img`（见 `manifests/images-sha256.csv` 的来源路径常量）。
2. 本机核哈希：`sha256sum` 逐个比对 `manifests/images-sha256.csv`（Git 镜像）与 `manifests/release-assets.csv`（Release 资产），或直接看 `../../RELEASE-ASSETS.md`（若存在于归档根）。
3. 刷 boot_a：`fastboot -s <DEVICE-SERIAL> getvar current-slot`（须为 `a`）→ `fastboot flash boot_a boot-qmp01.img` → `fastboot reboot`；回读校验 `dd if=/dev/block/by-name/boot_a bs=4096 count=7729 | sha256sum` 须等于 QMP01 全文哈希。
4. 刷 vendor_a：按 `../01-upgrade-process/FLASH-AND-ROLLBACK.md` 的 PNO01 记录刷写并回读核哈希（`a3e011a7...`）。
5. 刷 system_a：fastbootd 常规闪刷曾三度失败（留档见 `capture-text/TB371FC-20261216-OpenCode/MEDIA32/flash-attempt*.md`），已验路径为 TWRP root ADB 下 `dd bs=1048576 conv=fsync` 写 `/dev/block/mapper/system_a` + `sync && blockdev --flushbufs` + 回读 SHA256；完整脚本与门禁见 FLASH 文档第 3 节。先后顺序固定 boot → vendor → system，任一槽位异常即按回退资产停刷。
6. 启动验证（逐项）：`getprop sys.boot_completed` =1；`ro.boot.slot_suffix=_a`；`ro.zygote=zygote64`；`ps` 见 `mediaserver64`(media 域) 与 `system_server`；`init.svc.bootanim=stopped`；`lsmod` 见 `phy_qcom_qmp_combo Live` 且无重复关钟告警；静默 H.264 解码冒烟（方法见 MEDIA32 postflash 记录）；USB+无线双路 ADB 同 boot_id；`df -h /data` 与 debugfs `CP: Good`、`ioerr_cnt` 基线 0x3；SMB1396 `enable=0`。
7. 任一项失败：停刷 → 按镜像对应回退命令恢复（boot 回 KB01、system 回 RC9 raw、vendor 回 staged/PNO 前基线）→ 再动。

## 路线 B：从源码重建

### B1. 环境与上游锁定
- 主机：Windows + WSL Ubuntu 24.04（历史记录：WSL 直连 GitHub 受限时用 Windows git 经本机代理；见 `docs/PORTING` 对应分支与 `ACK-KNOWLEDGE.md`）。本仓在 WSL 侧的构建树位于 `/mnt/aosp17/...` 与 `/var/tmp/ack-61865-build`（历史路径，部分已清理）；重建时按 `../01-upgrade-process/SOURCE-MANIFEST-LOCKED.md` 的锁定表重新 sync，不要使用任何未记录的浮动分支尖端。
- 克隆本仓并切到开发线：`git clone <本仓> && git checkout exp/a17-qpr2-batch3`（`06eacc849`）。注意工作树 3 个未提交文件不在该提交内，差异见 `../manifests/batch3-uncommitted-3files.diff`，重建已验镜像时**不要**夹带它们。

### B2. 内核（ACK 6.18.65）
- 上游：AOSP `kernel/common`（android17-6.18 线，锁定提交见 SOURCE-MANIFEST-LOCKED；历史构建目录名 `kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`）。
- 工具链：Clang r596125（LLVM 22.0.2），`PATH` 前置其 `bin/`；`ARCH=arm64 LLVM=1 LLVM_IAS=1`。
- 配置：以 `configs/tb371fc-ack61865-planA-full.config` 为基底，叠加本仓 `configs/` 相关片段（144Hz、telmar 等按目标选配，见 `docs/PORTING/07-BUILD-BASELINE.md` 与各专题构建记录）。
- 补丁：按 `patches/ack-61865/`（0001–0016 系列）、`patches/display/`、`patches/touch/`（Novatek SPI 移植 107KB）、`patches/peripherals/`、`patches/platform/`、`patches/sensors/`、`patches/tb371fc/` 与 `aosp17/kernel/`、`aosp17/patches/` 的顺序应用；#04 的 QMP 补丁以 `capture-text/TB371FC-20261216-OpenCode/04-qmp/qmp-return-count.patch` 为最终版（Gemini 两轮复核后修订）。
- 构建：`make O=<out> -j16 Image`（历史约 2 分钟/轮，`nproc` 按机器调整）。产物版本串须为 `6.18.65-tb371fc-android16-firststage`。
- 模块 ABI 门禁（以 #04 为范例，见其 candidate-result 第 3 节）：候选 `.ko` 须与基线 boot ramdisk 原模块 vermagic 逐字一致、`depends` 与 `.modinfo` 哈希一致、`CONFIG_MODVERSIONS=y` 下未定义符号集合与 `__versions` CRC 逐项一致；不一致即停，不得靠改 vermagic 蒙混。

### B3. boot 镜像重打包（以 QMP01 为范例）
- 从基线 `boot-kb01.img` 解包（header v2），仅替换目标 `.ko`（先 `llvm-strip --strip-debug`），其余 kernel/dtb/ramdisk 元数据逐项不变；先做 empty repack 自检（`identical=True`）、再做替换后解包复验（`kernel_same/dtb_same/args_same=True`，cpio 仅目标模块变化）。详见 `capture-text/TB371FC-20261216-OpenCode/04-qmp/candidate-result.md` 第 2、5 节与本仓 `scripts/`、`tools/ack-workflow/` 的打包脚本。

### B4. vendor / system
- vendor（PNO01）：在 `a479a7c74` 的原生软件 PNO 基础上构建；逐文件来源与哈希见 Recheck 记录（`capture-text/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/`）。
- system（MEDIA32）：源码侧仅 `BoardConfig` 增加 `TARGET_DYNAMIC_64_32_MEDIASERVER := true`（提交 `06eacc849`），对 RC9 基线做最小 EROFS 手术（`mkfs.erofs` 日志与目录 diff 在 `capture-text/TB371FC-20261216-OpenCode/MEDIA32/`），保证仅 mediaserver 动态 64/32 变化；手术后文件标签/owner/mode 与基线逐项核对（同目录 `media64-*.txt`）。
- 完整 AOSP 树构建（RC 系列）按 `capture-text/TB371FC-20261209-A17-RC1/` … `TB371FC-20261210-A17-RC9/` 各目录的脚本与日志复演；本归档不另编造未留档的构建命令，目录内文件即权威记录。

### B5. 固件与配置附件
- `private-blobs/firmware/`（143 文件）与 `private-blobs/SHA256SUMS.txt`、`configs/*.config`、`manifests/android16-6.12.lock.xml` 均在本仓根目录原路径，随分支 checkout 即得；缺一即无法复现，清单见 `../03-source-pointers/SOURCE-MAP.md`。

## 完成判定

路线 A 完成 = 三镜像哈希与在机回读一致 + 验证清单全过。
路线 B 完成 = 重建产物与已验镜像逐字节一致（或差异仅限记录在案的构建不可复现项，并给出逐文件 diff）+ 同一验证清单在真机复测通过。任一路径下带坞 DP、充电泵、合盖休眠等未验收项仍按题号状态另行推进，不得顺带宣布通过。
