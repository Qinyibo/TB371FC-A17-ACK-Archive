# 构建基线 · 内核 / boot / vendor / system

细节权威记录分散在本仓 `docs/PORTING/`、`ACK-KNOWLEDGE.md` 与 `capture-text/` 各 RC/题号目录；本页只汇编可复现的最小命令与门禁，不另造命令。

## ACK 6.18.65 内核

```text
PATH=<clang-r596125>/bin:$PATH
ARCH=arm64 LLVM=1 LLVM_IAS=1
make O=<out> -j16 Image        # 历史约 2 分钟；产物版本串须为 6.18.65-tb371fc-android16-firststage
```

- 配置基底：`configs/tb371fc-ack61865-planA-full.config`；按目标叠加 `configs/` 对应片段（见 `docs/PORTING/07-BUILD-BASELINE.md`）。
- Linux 6.18.64 参考线（硬件验证用）：`Image.gz` + SM8250 参考 DTB + 模块哈希与逐字节复编记录见 `evidence/build/2026-11-20-linux-6.18.64-reference.md`，等级 `BUILD_ONLY`，不得冒充 Android 可启动镜像。
- 模块 ABI 门禁（每块进 boot 的 `.ko` 必做，范例 #04）：候选模块与基线 ramdisk 原模块对比 vermagic（须逐字为 `6.18.65-tb371fc-android16-firststage SMP preempt mod_unload modversions aarch64`）、`depends`/`.modinfo` 哈希、未定义符号集合及 `__versions` CRC 逐项一致；`CONFIG_MODVERSIONS=y`（BASIC_MODVERSIONS）。对比日志在对应题号 `*-result.md` 第 3 节（如 `capture-text/TB371FC-20261216-OpenCode/04-qmp/candidate-result.md`）。

## boot 重打包（header v2，无 vendor_boot/init_boot）

1. 解包基线 boot（KB01），记录 kernel/dtb/ramdisk 与 args 哈希（KB01 全文 SHA256 `12738a6650a52f4bfed2372624ce18945de3102bd649a99b3de47a13682147bd`，31,657,984 B）。
2. Empty repack 自检：原样重打须与基线逐字节一致（`identical=True`）。
3. 仅替换目标 payload（模块先 `llvm-strip --strip-debug`），再解包复验：kernel/dtb/args 不变、cpio 仅目标文件差异、metadata 一致（#04 实录：cpio 196 entries）。
4. 打包脚本在本仓 `scripts/` 与 `tools/ack-workflow/`、`aosp17/kernel/*/build-*.sh`、`repack-kernel.sh` 等（见 `../03-source-pointers/SOURCE-MAP.md`）。

## vendor（PNO01）

- 基底为原生软件 PNO 分支（提交 `a479a7c74`，Wi-Fi 资源覆盖层暴露原生 PNO）。完整构建/核验记录在 `capture-text/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/`；成品 `vendor-pno01.img`（110,534,656 B，`a3e011a7...`）在 Release `images-20261216`。分区级手术细节（文件增量、标签/owner/mode）以该目录清单为准，本文不另行概括以免丢失关键参数。

## system（MEDIA32，EROFS 最小手术）

- 源码仅 `BoardConfig.mk` 增加 `TARGET_DYNAMIC_64_32_MEDIASERVER := true`（提交 `06eacc849`）。
- 对 RC9 基线（`system-rc9.raw`，1,328,943,104 B）做 EROFS 手术：`mkfs.erofs` 全量日志、旧/新目录树 diff、mediaserver 二进制的符号/依赖/标签核对均在 `capture-text/TB371FC-20261216-OpenCode/MEDIA32/`（`mkfs-erofs.log`、`media64-*.txt`、`rc9-vs-media32-*`）。
- 手术后验收：动态 64/32 的 `mediaserver_dynamic.rc` 生效、64 位 `mediaserver64` 运行、标签 `u:object_r:mediaserver_exec:s0`、静默 H.264 冒烟过（见同目录 `postflash-verify.md`）。

## 完整 AOSP 17 构建（RC 系列）

- 逐轮脚本、日志与镜像哈希在 `capture-text/TB371FC-20261209-A17-RC1/`、`…-RC2/` … `capture-text/TB371FC-20261210-A17-RC9/`（含 GOLD 回退与 PRE-RC1 备份目录）。复现时按各目录内脚本顺序执行，版本以目录名为准（RC9 为 MEDIA32 手术基线）。
- 构建依赖锁定（A16 线 50 项目）见 `manifests/android16-6.12.lock.xml`；A17 线以上游锁定表为准（`SOURCE-MANIFEST-LOCKED.md`）。

## 主机环境注记（历史实录，非本归档的新增要求）

- WSL Ubuntu 24.04 为主要构建环境；历史记录中 WSL 直连 GitHub 受限时改用 Windows git（代理配置见 `ACK-KNOWLEDGE.md` 第 1 节注记，地址已脱敏）。
- 平台工具：`D:\TB371FC\platform-tools\adb.exe` / `fastboot.exe`（USB 直连）；设备序列号在归档中以 `<DEVICE-SERIAL>` 表示。
