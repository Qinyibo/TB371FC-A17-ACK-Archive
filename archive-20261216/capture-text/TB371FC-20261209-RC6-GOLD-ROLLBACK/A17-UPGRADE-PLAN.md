# Android 17 (AOSP 17 QPR2) 升级就绪度盘点与升级计划
日期：2026-12-09（盘点时点） 基线：RC6 GOLD（见 README-GOLD.md）

## 1. 盘点结果

### 1.1 仓库分支 `origin/collab/aosp17-qpr2-offline-prep`
- 本地未找到该分支的任何克隆：`git ls-remote` 精确查询 smith-dog/kernel-tb371fc 远端为
  空结果（远端仅有 main/dev 两分支）；WSL 的 ack 工作区（/hy-tmp/ack-61865-planA/repo）
  是无 .git 的导出版；Windows 侧 D:\TB371FC-work 仅 kernel-tb371fc 一个 .git。
- 文档 `HANDOFF.yaml`、`01-MIGRATION-ASSESSMENT-AND-PITFALLS.md`、
  `03-LINUX618-8GB-MEMORY-TUNING.md` 在已搜索位置（D:\capture、用户主目录、
  D:\tb371fc-downloads、D:\TB371FC-work、ack 仓库）均不存在。
- D:\tb371fc-downloads\aosp-hi 是 hardware/interfaces 的 TUNA 镜像子仓库（25Q3 基线），非整树。
→ 结论（开放问题）：该分支看似存在于某个未克隆到本地的远端仓库。需要确认仓库全名（GitHub 组织/仓库名）后才能拉取、`repo sync` 或至少取下 HANDOFF 文档。`gh` CLI 已装但未登录。

### 1.2 Android 17 GSI `system.img`
- 本地没有 Android 17 GSI。仅有的 system.img 是 12 月 3–5 日的三个 A16 时期 EROFS 测试载荷
  （test-182 / test-186 / TB371FC-281，1.6–1.7 GB），非官方 GSI、非 A17。
→ 路线结论：没有现成 A17 GSI 可直接刷，**需要从源码构建 A17（system+vendor）**，
   或先取得官方/可信的 A17 GSI 后再评估（见 §3 硬门槛，GSI 单刷路线大概率被 VNDK 门槛挡住）。

### 1.3 源码与工具链
- 完整 AOSP 源码树：本地无（无任何 envsetup.sh）。需 repo sync AOSP 17 QPR2（可经清华 TUNA 镜像，
  已验证 git 镜像可达）。
- 工具：make/gcc/g++/python3/git/ninja 已有；`repo`、bazel、ccache 缺失（apt/pip 可装）。
- 磁盘：WSL 可用 226 GB（/dev/sdd 1007G 中已用 731G），整树同步+构建通常需 200–350 GB，
  必须先扩容 WSL（或在 D: 6.1 TB 空闲盘上新建专用 vhdx 工作区，推荐后者以免动现有环境）。
  Windows 侧：C 162 GB、E 315 GB、G 154 GB 可用。
- 网络：GitHub 与 TUNA git 可达；个别 apt 源失败过一次（llvm），主干可用。

## 2. 当前几何与兼容基线（RC6 实测）

- super 总量 12,884,901,888 B（12 GiB，物理分区 sda6）；逻辑分区已分配约 11.98 GiB：
  system_a 9,932,111,872 / system_ext_a 2,013,265,920 / vendor_a 899,739,648 /
  product_a 16,777,216 / odm_a 15,138,816 → **几乎无剩余**。
- vendor_a 858 MiB 固定；boot_a 96 MiB（当前镜像 63.5 MiB，余量充足）；
  metadata 分区仅 16 MiB（已只读快照，sha 9e5fca05…）。
- vendor 现状：VINTF manifest target-level=5；fstab0 无 formattable、FBE v2
  (aes-256-xts:aes-256-cts:v2)+metadata_encryption=aes-256-xts；
  KeyMint AIDL 服务在册（IKeyMintDevice + RemotelyProvisionedComponent +
  keystore2 + GateKeeper）；ro.hardware.egl=mesa；gralloc.kona.so 59,952 B
  （4.19 世代 blob，RC 轮次保留）；camera provider legacy/0-2 v2.5。

## 3. 16→17 硬门槛与风险

a) 容量/几何
- A17 的 system+system_ext 实测体积未知（构建后才知），大版本通常再涨 5–20%。
  若超出现有逻辑分配，需在**不物理擦除 super 本体**的前提下用 lpmake 重排 super 内逻辑布局
  （super 是独立物理分区 sda6，与 userdata/metadata 物理分离；重排逻辑布局不触碰 /data 与
  /metadata），或构建时收紧分区体积上限。**禁止**以扩大 super 为由动 userdata/metadata。
- vendor_a 858 MiB 固定：A17 vendor 若超出（如新 HAL 库增多），需先测体积再决定是否裁剪
  （如移除 4.19 的 audio_wcd938x{,_slave}.ko 等死重）或重排。

b) boot/vendor 同步项（A17 下必须处理）
- boot 头 os_version 11.0.0 → 17.0.0、patch level 更新（纯打包参数）；
- VNDK 36→37 为硬 ABI 门槛：现 vendor 的 .so 链 VNDK36，A17 system 提供 VNDK37，
  GSI 单刷极可能在加载期符号/版本不符而崩 —— 这是“必须整包构建 vendor”的主要理由；
- VINTF：manifest target-level 需对齐 A17（现 5），kernel fragment 同步；
- 图形栈：composer/camera provider 版本门槛、Mesa freedreno 与 A17 EGL/Vulkan ICD 接口、
  gralloc.kona（4.19 世代）与 A17 gralloc 接口的兼容性 —— 后者此前已决定“上机实测若触发
  SF 崩溃再补 CrOS Gralloc0 shim”，在 A17 下该风险更高，需单列验证点；
- 音频：AIDL audio HAL 版本、wcd938x machine 路由（/proc/asound 仍只有 FirstTFA 卡）、
  USB 音频链在 A17 init 里的等价加载点；
- SELinux：plat/vendor sepolicy 版本对齐（当前 cmdline 为 permissive，有缓冲）；
- 内核：继续使用已验证的 6.18.65 + RC6 DTB（920ba455…）与 ramdisk 模块链逻辑，
  first_stage_init 对 A17 fstab/dm 格式的适配需在构建阶段确认（fstab 保持无 formattable）。

c) /data（FBE/Keymint/metadata）保数据策略
- 现网：FBE v2 + metadata_encryption，密钥目录在 /metadata/vold/tb371fc/metadata_encryption；
  Gatekeeper 硬件路线（Goodix），用户此前报告无 PIN，解锁风险相对可控。
- 16→17 是 Android 支持的原地升级路径，但跨度下 KeyMint HAL 版本、keystore2 数据库版本、
  FBE 策略版本任一不匹配都可能导致 /data 解锁失败。
- 策略（硬性）：①全程不写 metadata/userdata 分区、不给二者加 formattable；②升级前已有
  metadata 只读快照（GOLD/full/metadata.snapshot.img）+ RC6 GOLD 回退三件套；
  ③A17 首试只换 system/vendor 逻辑分区（fastbootd 或 TWRP dd），/data 原样保留；
  ④若解锁失败，立即回退 GOLD 三件套——/data 与 metadata 全程未动、仍能被 A16 解锁，无数据损失；
  ⑤A17 vendor 的 fstab0 必须与 GOLD 版一样无 formattable（构建验收项）。

## 4. 分步升级计划（每步可单步回退 RC6 GOLD）

Phase 0 — 冻结基线（本次已完成）：RC6 GOLD 归档 + 本盘点。
Phase 1 — 取得源码与分支：确认 `origin/collab/aosp17-qpr2-offline-prep` 的仓库全名 →
  在 D: 新建专用 WSL 工作区 vhdx（≥400 GB），装 repo/bazel/ccache，经 TUNA 镜像
  repo sync AOSP 17 QPR2 + 拉取该分支的 HANDOFF/迁移文档并逐项对齐本计划。
Phase 2 — 构建 A17 system+vendor（离线）：设备树沿用已验证项（RC6 DTB、ramdisk 模块链、
  无 formattable fstab）；VINTF level、VNDK37 链接、gralloc 兼容方案在这一阶段定死；
  产物先做体积核对（system/system_ext/vendor 对 super 布局）与静态核验
  （boot 头、fstab 审计、AVB 标志与 orange 解锁状态一致）。
Phase 3 — 布局决策：若实测体积超出现有逻辑分配，用 lpmake 重排 super 逻辑布局
  （只动 super 分区内部，不碰 userdata/metadata），并离线验证新 super 布局表。
Phase 4 — 真机首试（单变量）：fastboot set_active a → TWRP/fastbootd 只替换
  system_a+vendor_a（boot 仍 RC6 内核或换 Phase 2 的配套 boot，二选一在刷前定死）→
  不清 /data 直接开机；第一时间核查 boot_completed、SF、/dev/dri、/data 解锁状态。
  任何异常 → 按 GOLD 顺序回退（二进制 dd 回读校验与 RC6 时相同）。
Phase 5 — P0 真机体验：与 RC6 同一套五项（外放/录音/前后摄闪光/指纹/H.264 播放）
  + 传感器 41 项复核；通过后冻结为 A17 GOLD2 并回写 GitHub 分支。

## 5. 需要 Gemini 复核拍板的问题
1) 分支 `origin/collab/aosp17-qpr2-offline-prep` 到底在哪个仓库（本地与 kernel-tb371fc 均未见）？
2) 是否接受“整包构建 A17 system+vendor”（而非先拿 GSI 试探）这一路线？若坚持先试探 GSI，
   需要一份明确来源的 A17 arm64_ab GSI（本地没有）。
3) 内核继续用已验证的 6.18.65+RC6 DTB 固定不变，是否同意作为 A17 的唯一基线？
4) super 重排（仅逻辑布局）是否在你的可接受范围内（物理上不触碰 userdata/metadata）？
