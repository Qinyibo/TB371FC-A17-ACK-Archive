# M3 首次交付路线核验 · 2026-12-14

本轮为只读核验。设备仍是 Boot20 + Vendor21，Android 上运行于 permissive。检查通过不代表新包已刷入，不替代写前电量、Fastboot 产品名、序列号、解锁状态、槽位与同机回读。

## 交付差异

[五件完整哈希和路径](anchors.sha256) · [实机精确字节回读](readback.log) · [分区组合与镜像检查](full.log) · [现机 VINTF 文件](active-vintf.sha256)

| 顺序 | Boot | Vendor | 与上一组的实际差异 |
|---|---|---|---|
| 现机 | Boot20，31,338,496 B | Vendor21，105,164,800 B | 两个 SHA-256 与平板 A 槽回读相同。此为原始回退锚点 |
| 1 | Boot20 不变 | WLAN24，105,164,800 B | 仅两份 SELinux 文件内容和三个 QCA6390 固件标签变化，固件字节未变 |
| 2 | Boot23，31,592,448 B | Vendor23，105,209,856 B | 同一内核 ABI 迁移。内核和 100 个首阶段模块变化，Vendor 仅 14 个同批模块变化 |

- 对 boot v2 的两个实际压缩内核分别提取 IKCONFIG，与对应构建 .config 相同。DTB、cmdline、装载地址与 189 个 ramdisk 条目的清单、顺序和元数据一致。除 100 个 .ko 外，其余 ramdisk 内容不变。
- 机上 48 份系统、Vendor、APEX 清单及兼容矩阵与 real21 输入全部哈希一致。构建时打包目录的 apex-info-list 与现机有两个 lastUpdateMillis 不同，不拿旧文件冒充现机。使用现机全套 48 份输入，依次映射三个只读 EROFS 的实际 Vendor 给主机 AOSP checkvintf，三组均 COMPATIBLE。每张 630 条目，0 unlabeled。没有在设备里跑候选镜像。
- 直接用镜像内的所有模块核对两套已验证构建表。正确组合全部匹配。20+23、23+WLAN24、23+21 均恰有 14 个 Vendor 模块错误，应拒绝。首次配对不能夹带功耗表、PS5169、ICC、触控或其他实验。模块 ABI 的配对回退点为第 1 步经设备验证后的 Boot20 + WLAN24，再单独恢复 Vendor21 才是夜间基线。
- [权限核查](policy.log) 利用 AOSP libsepol 检查实际合并策略。WLAN24 和 Vendor23 策略哈希相同，内核有权读取并加载这三份已标记固件，无权写入；通用 vendor_firmware_file 并未开放 firmware_load。此修改消除一处休眠期权限缺口，不会打开软件 PNO。

## init 与模块验收

[机上 12 项](live-rc.log) · [原检查反例](before.log) · [回归测试](negative.log) · [本次主机检查补丁](trigger-only.patch)

- 机上 ro.hardware 为 tb371fc，系统主 init.rc 明确导入 hw/init.tb371fc.rc，音频从上层 init 目录加载。两份 rc 和源码哈希相符。12 个应自动加载的模块均为 Live，SMB1396 的 enable 初值为 N。模块存在不能证明外设功能通过。
- DeepSeek 作业 3f6729c77ab208c083c2f6cfc253b3fb 指出旧检查会把未触发动作计入交付。在独立副本复现后，本地主机检查提交 9d86b20f2da39b4ce79713badc67b19989ebfaa5，按实际脚本路径、四个阶段及完整板级文件校验。包含参数漂移、不可触发动作、非导入目录等 10 项反例均被拒绝。这个提交只动主机验收，待上机的 WLAN 和 ABI 变更未提交。
- modules35 的历史序列仍固定从 79e6a3990 开始，在该隔离序列完成后可对 aosp17 子目录施加 [衔接补丁](after-modules35.patch)。它对那版将载入职责迁至 vendor_modprobe 的检查器保留同类约束，不要叠入当前 insmod 基线。[复核](combined.log) 为 98 个 Boot、17 个 Vendor 模块，15 个自动请求，650 条目。该综合包仍仅限离线验证。
- 本轮主机临时工作目录为 Ubuntu-24.04 的 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/delivery44，挂载均在私有命名空间内。结果日志以 full.log 为准。
