# TB371FC · test-211 系列构建说明

- 日期：2026-12-04
- 主机：Windows + WSL Ubuntu-24.04，**全程未连接设备，未运行 adb / fastboot**
- 基线：`/mnt/d/capture/test-206-direct-ack-vbmeta-uevents/test-206.img`
  （57,110,528 B，SHA-256 `fd1c7b398635f598555118f8897344be90b4106daeded12da36b23d04f71b08e`）
- 工具链：`/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/{mkbootimg,unpack_bootimg}.py`，`fdtput`/`fdtget`/`fdtdump` 用 `/usr/bin` 版本
- 产物目录：`D:\capture\test-211-dtb-metadata-byname\`（= `/mnt/d/capture/test-211-dtb-metadata-byname/`）
- 仓库 `TB371FC-ack156-qualification` **只读**，未修改任何文件

---

## 0. 产物总览

| 镜像 | 变量（相对上一级基座） | 文件大小 | SHA-256 |
|---|---|---|---|
| `test-211.img` | **A**：DT `/firmware/android/fstab/metadata/dev` → `/dev/block/by-name/metadata` | 57,110,528 | `a9ec8da5ee89b39d5728cb34f249e8423dfa46ae724733a5fba463e30d5c8ea1` |
| `test-211m.img` | **B**：`test-211` + initramfs `/init` 里的 ACK211 早期标记 | 57,110,528 | `ac943b9f128454476c1c8fa4f7784f0d26557ff4dd07bf3444b67aacc602d15c` |
| `test-211e.img` | **C（追加）**：`test-211` + cmdline 前置 `earlycon=msm_geni_serial,0xa90000` | 57,110,528 | `98f2173b10ae7237a1bcb439d762f9d1495e1d5a20c35d18c0b58b5e70349011` |

三个镜像共用的、不变的部分（`inspect.json` 已逐项核对）：

| 字段 | 值 |
|---|---|
| `header_version` | 2 |
| `page_size` | 4096 |
| `os_version` / `os_patch_level` | `99.87.36` / `2099-12`（**未改动**，沿用上一轮故意设置的高值） |
| `kernel_size` / `kernel_sha256` | 49,399,816 / `1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1` |
| `dtb_size` / `dtb_sha256` | 115,150 / `f00367bd5ff014c212c94252497700b45feab0a79441e1d97909a81d6e1f785a` |
| `ramdisk_sha256`（211 / 211e） | `f11fb599edbbcbbc1065bc309a7e4c38253da68b9187442b6f168937b59790be`（7,581,981 B） |
| `ramdisk_sha256`（211m） | `8fb5652b204a7fa5b90d8db131aff990daf9fe9fb397ad18c4247e700da61a9e`（7,582,497 B，+516 B） |

即：**211 与 211e 的 kernel / ramdisk / DTB 完全相同，只差 cmdline；211m 的 kernel / DTB / cmdline 完全相同，只差 ramdisk。**

---

## 1. 任务 A — `test-211.img`（DT metadata 的 `dev` 属性）

### 1.1 改了哪一个属性

只改了设备树里一个属性的值，节点与属性集合完全沿用 `test-208`：

```
/firmware/android/fstab/metadata {
    fsmgr_flags = "wait,first_stage_mount";
    mnt_flags    = "noatime,nosuid,nodev";
    type         = "ext4";
    dev          = "/dev/block/by-name/metadata";   /* 208 是 /dev/block/sda11 */
};
```

- `parts` 属性**没有**加（`first_stage_mount.cpp:782-783` 会按 `parts` 拼槽后缀成 `metadata_a`，必须避免）。构建脚本里对 `metadata` 节点和 `/firmware/android/fstab/*` 下其它节点的 `parts` 做了显式断言。
- `fsmgr_flags` 不含 `slotselect` / `logical`，因此不会被槽逻辑改写。

### 1.2 DTB 来源与做法

1. 解包 206 → `dtb`(114,998 B)、`kernel`、`ramdisk`、cmdline。
2. 取 `test-208` 的 `board.dtb`。已核对：
   - `test-208-dtb-metadata-first-stage/board.dtb` 与 `test-208.img` 内嵌的 DTB **逐字节相同**；
   - 206 的 DTB 与 208 的 DTB 的 fdtdump 内容级差异**只有** `/firmware/android/fstab/metadata` 这一个新增节点（34 行 unified diff，其中 6 行是新增内容行，其余是 blob 容器头 `totalsize`/`off_dt_strings`/`size_dt_struct` 的自然位移）。
   ⇒ 所以 208 的 DTB ≡ 206 的 DTB + 该节点，211 = 208 的 DTB + 改一个属性值 ⇒ 211 = 206 的 DTB + 该节点（dev 取正确值）。
3. `fdtput -t s <dtb> /firmware/android/fstab/metadata dev /dev/block/by-name/metadata`
   （不加 `-c`，属性已存在，原位替换，不动属性顺序；不加 `-p`，避免把属性搬到节点末尾）。
4. 按 206 的参数重新 `mkbootimg`（`--header_version 2 --pagesize 4096 --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12`）。

### 1.3 DTB 内容级 diff 断言（**内容断言，不是行数断言**）

工具：`workspace/dtbdiff.py`（对两份 `fdtdump` 输出做 `difflib` 序列比对，**排除 fdtdump 的 blob 容器头注释行** `// totalsize:` 等，只比对设备树**内容**行）。

**206 → 211**（`dtb-content-diff-206-vs-211.txt`）：

```
REMOVED=0
ADDED=6
--- removed content lines ---
--- added content lines ---
+                metadata {
+                    fsmgr_flags = "wait,first_stage_mount";
+                    mnt_flags = "noatime,nosuid,nodev";
+                    type = "ext4";
+                    dev = "/dev/block/by-name/metadata";
+                };
OK: added content lines match expected-added-206-vs-211.txt exactly
RESULT: PASS
```

断言：**删除 0 行内容行；新增恰好 6 行内容行，且这 6 行与 `expected-added-206-vs-211.txt` 逐行完全相等**（脚本里是 list 相等比较，不是计数比较）。6 行分别是 `metadata {`、4 个属性行、`};`。

**208 → 211**（`dtb-content-diff-208-vs-211.txt`）：`REMOVED=1 / ADDED=1`，且这两行分别与 `expected-removed-208-vs-211.txt`、`expected-added-208-vs-211.txt` 逐行相等：

```
-                    dev = "/dev/block/sda11";
+                    dev = "/dev/block/by-name/metadata";
```

⇒ 相对 208，**唯一**改动就是这一个属性值；相对 206，唯一改动就是新增该节点。

### 1.4 “boot header 其余字段与 206 完全一致”的核对

- 构建脚本把 206 的 `unpack_bootimg` 头部日志与 211 的头部日志做归一化 diff（只把 `dtb size:` 一行换成占位符，因为 DTB 长度必然变化），结果 **diff 为空**（`boot-header-diff-206-vs-211.txt` 是 0 字节文件）。
  即 `kernel_size`、`kernel/ramdisk load address`、`second`、`tags`、`page_size`、`os version`、`os patch level`、`header version`、`product name`、`command line args`、`additional command line args`、`recovery dtbo *`、`header size`、`dtb address` 全部与 206 一致，只有 `dtb size` 从 114,998 变成 115,150。
- 反解校验：解包 211 后 `cmp` 逐字节比对 → `kernel`、`ramdisk`、`dtb` 三件与送进去的源文件一致；cmdline 与 206 完全一致。
- `inspect.json`（`scripts/inspect-boot-v2.py`）给出 header v2 / page 4096 / os_version 99.87.36 / kernel_sha256 / ramdisk_sha256 / dtb_sha256。

---

## 2. 任务 B — `test-211m.img`（“早于 USB 的标记”）

### 2.1 写在哪个分区、哪个偏移、什么签名

| 项 | 值 |
|---|---|
| 分区 | **`logfs`**（8 MiB，实测可挂载为 FAT12，当前目录为空；TWRP 路径 `/dev/block/bootdevice/by-name/logfs`，Android 侧 `/dev/block/sde53`） |
| 字节偏移 | **`8388352` = `0x7FFE00`**（8 MiB 体积的最后 512 B 扇区起点） |
| 长度 | 16 字节 |
| 签名 | **`ACK211MARKER0001`**（16 字节 ASCII，NUL 结尾，不写 NUL） |

选 `logfs` 而不是 `logdump` 的理由：`logdump`(64 MiB) 是 bootloader 的崩溃日志落盘区，`logfs` 是空 FAT12 且当前无内容，写入不覆盖任何既有数据；`0x7FFE00` 必然落在 FAT12 的**数据区**（数据区一直延伸到卷尾），因此**不会碰 FAT 表和根目录**，TWRP 仍可正常挂载（`fsck` 会看到一个孤立簇，属预期）。

### 2.2 写入时机与实现

改的是 initramfs 的 `/init`（busybox sh）。插入点是 `sysfs` 挂载之后、**任何 USB gadget 动作之前**：

```
log 'entered initramfs'
"$bb" mount -t proc proc /proc || stop 'could not mount proc'
"$bb" mount -t sysfs sysfs /sys || stop 'could not mount sysfs'
<<< 此处插入 ack_marker_try / ack_marker_write 函数定义与调用 >>>
"$bb" mkdir -p /sys/fs/pstore
...
"$bb" mount -t configfs configfs /sys/kernel/config || stop 'could not mount configfs'
... 等待 UDC（最多 30 s）...
<<< 此处才创建 CDC ACM gadget >>>
```

写入逻辑（`init-211m-patched.txt` 有完整副本）：

1. 遍历 `/sys/class/block/sd*`，用 `grep -Fxq "PARTNAME=logfs"` 精确匹配分区（与本 ramdisk 里既有的 `read_boot_head()` 用 `PARTNAME=boot_a` 的写法一致），**不硬编码 `sde53`**。
2. 读 `/sys/class/block/<dev>/dev` 得到 `major:minor`，`mknod` 出临时块设备节点 `/dev/ack-marker`。
3. `printf '%s' "$signature" | dd of=/dev/ack-marker bs=1 seek=8388352 count=16 conv=notrunc`
   （已核对本 ramdisk 的 busybox 支持 `dd` 的 `bs/count/seek/conv=notrunc`；`conv=notrunc` 避免对块设备做 O_TRUNC。）
4. 读回校验不需要（写失败即视为未写）；结果写 `/dev/kmsg`：
   - 成功 → `ACK211_MARKER_WRITTEN part=logfs offset=8388352 signature=ACK211MARKER0001`
   - 失败 → `ACK211_MARKER_MISSING ...`
5. **尽力而为**：失败只记日志，不 `stop`、不影响后续流程；最多重试 10 次（1 s 间隔，仅在分区尚未出现时消耗）。

### 2.3 从 TWRP 读回

```
# 16 字节签名（推荐）
dd if=/dev/block/bootdevice/by-name/logfs bs=1 skip=8388352 count=16 2>/dev/null | od -An -tx1
# 或者
dd if=/dev/block/bootdevice/by-name/logfs bs=1 skip=8388352 count=16 2>/dev/null | xxd
# 等价写法（按扇区读，0x7FFE00 / 512 = 16383）
dd if=/dev/block/bootdevice/by-name/logfs bs=512 skip=16383 count=1 2>/dev/null | xxd | head -1
```

期望输出：`41 43 4b 32 31 31 4d 41 52 4b 45 52 30 30 30 31`（即 `ACK211MARKER0001`）。

若 `logfs` 能挂载，也可 `mount` 后 `xxd /sdcard/<logfs-mount>/<file>`；但本标记是**裸块偏移**写入，不会出现在目录列表里，必须用 `dd` 按偏移读。

### 2.4 这个标记的必要条件 / 不能证明什么

**必要条件（标记存在的充要前提）**：

- ACK 内核**已经启动**并且跑到了 initramfs 的 `/init`；
- `/sys` 已经挂上，且 `logfs` 分区的块设备在 sysfs 中可见（`PARTNAME=logfs`）；
- 该分区当时**可写**（UFS 未被置只读）——本轮 `/init` 在 `tb371fc-android-guard prepare` 把存储置只读**之前**执行，所以这一条成立；
- `dd` 成功。

换句话说：**标记存在 ⇒ 启动器（ABL/UEFI）确实把控制权交给了 ACK 内核，且内核至少跑到了 initramfs 用户态。**

**它不能证明**：

- 不能证明内核跑完了 Android 首阶段、不能证明 `/data` 挂载成功、不能证明 SELinux 生效、不能证明 Android 起来了；
- 不能定位“标记写入之后”到底死在哪一步（gadget 枚举、CDC 绑定、Android init、`/metadata` 挂载、`/data` 挂载……）；
- **标记缺失 ≠ ABL 拒载**：也可能只是分区没出现、分区当时只读、或 `dd` 失败。所以必须同时看 `/dev/kmsg` 里那条 `ACK211_MARKER_MISSING`（有这条 = 内核确实起来了但写标记失败；连这条都没有 = 内核很可能没到 initramfs 用户态）。

### 2.5 ramdisk 改动范围（单变量 B 的证明）

- cpio 归档是 `070701` newc 格式，共 74 条记录（73 个成员 + `TRAILER!!!`）；用 `cpio-replace.py` 做**外科式替换**：只重写 `init` 这一个成员的 header（filesize + 校验和）与内容，其余 72 个成员的 header/名字/填充/数据**逐字节原样拷贝**，`TRAILER!!!` 及其后的 304 字节填充同样原样保留。
- 工具本身先做**回环自检**：用原 `init` 内容回写，归档必须与原归档 `cmp` 逐字节相同（通过）。
- gzip 参数与原归档一致：头 10 字节 `1f8b 0800 0000 0000 0203`（`gzip -n -9`，无文件名/时间戳，XFL=2，OS=3），与 206 的 ramdisk 完全相同。
- 结果：成员列表完全一致，**只有 `init` 的内容摘要变化**（`ramdisk-cpio-diff-211-vs-211m.txt` 逐成员列出 211 与 211m 的 sha256）。
- `/init` 由 5,841 B 变为 7,746 B（+1,905 B 标记代码）；`sh -n` 语法检查通过（原始与打补丁后都通过）。
- kernel / DTB / cmdline 与 211 逐字节相同（`cmp` 校验）。

---

## 3. 追加变体 — `test-211e.img`（cmdline 前置 `earlycon`）

### 3.1 改了什么

```
211 : rdinit=/init raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 lsm=... printk.devkmsg=on
211e: earlycon=msm_geni_serial,0xa90000 rdinit=/init raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 lsm=... printk.devkmsg=on
```

- 长度 506 → 540 字符（+34）。
- `console=ttyGS0` **保留在原位**；其余参数逐字节不变（脚本断言 `(cmdline+extra)[34:] == 211 的 cmdline`）。
- kernel / ramdisk / DTB 与 211 **逐字节相同**（`cmp` 校验）；只有 cmdline 变了。

### 3.2 v2 header 的 511 字节切分 —— 以及为什么这台机器上没问题

boot image **header v2** 的命令行是**两个**字段：`cmdline`(512 B) + `extra_cmdline`(1024 B)。540 > 511，所以 AOSP 的 `mkbootimg.py:572` 会自动切分：

```
cmdline  field = 511 B : earlycon=msm_geni_serial,0xa90000 rdinit=/init ... androidboot.verifiedboots
extra_cmdline    = 29 B : tate=orange printk.devkmsg=on
```

拼接后 `cmdline + extra_cmdline` **精确等于**期望的完整命令行（脚本断言，见 `expected-cmdline-211e.txt`）。

**这台机器的启动器确实会把两段拼起来交给内核**，证据（本机实测记录）：

- 本项目此前为同一台设备构建并刷入的镜像里就有这种切分：`test-183` / `test-189` / `test-190` 的 header v2 cmdline 字段恰好 511 字节，`extra_cmdline` 182 字节（合计 693）。
- 更直接的证据：`docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md:37` 记录 test-015 的复测在 CDC 上抓到 **`ncpus=4`**；而 test-015 的 `maxcpus=4` 位于 751 字符命令行的**第 743–751 字符**，即完全落在 `extra_cmdline` 区域内。`ACK-KNOWLEDGE.md:207` 亦记录 test-128 “仅 `0-3` 四颗小核在线”。
  ⇒ `extra_cmdline` 里的参数**确实生效**，说明启动器做了拼接。

**残余风险（必须写明）**：若某个 bootloader 实现忽略 `extra_cmdline`，则 `earlycon=...`（在最前面）仍然生效，但命令行尾部会丢 29 个字符，即 `androidboot.verifiedbootstate=orange` 退化成 `androidboot.verifiedbootstate`（无值），并丢掉 `printk.devkmsg=on`。本机证据不支持这种可能，但这是 211e 与 211 之间唯一的行为差异面。

### 3.3 header 字段核对

`boot-header-diff-211-vs-211e.txt` 逐字段对比：除 `cmdline` 与 `extra_cmdline` 两行标 DIFF 外，`header_version / kernel_size / ramdisk_size / second_size / page_size / os_version / name / image_id / recovery_dtbo_size / recovery_dtbo_offset / header_size / dtb_size` 全部 **SAME**。
（`image_id` 是 kernel+ramdisk+dtb 的 SHA-1，与 cmdline 无关，所以也相同。）

---

## 4. 任务 C — `CONFIG_F2FS_FS_SECURITY=y` 内核的可行性

### 4.1 三份“已开启该选项”的配置分别属于哪个内核

| 配置 | `kernel.release` | 源码树 | 判定 |
|---|---|---|---|
| `/var/tmp/tb371fc-ack-ufs-fbe.JCvGna/.config` | `6.18.65-tb371fc-android16-firststage` | `.../source` → **符号链接到 206 的源码树** `/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a` | ✅ **同一份源码、同一版本** |
| `/var/tmp/tb371fc-r108-kexec-recovery/out/.config` | `4.19.325-perf+-recovery-kexec` | `/var/tmp/tb371fc-r108-kexec-recovery/work/r108-src` | ❌ 4.19 recovery 内核，版本不同 |
| `/var/tmp/tb371fc-r108-kexec-recovery/work/r108-out/.config` | — | 同上（该目录只有 `.config` + `Module.symvers`，**没有任何编译产物**） | ❌ 同上，且无产物 |

206 用的内核本体（已核对逐字节相同）：

```
/var/tmp/ack-61865-build/out/arch/arm64/boot/Image
sha256 1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1
     == test-206.img 里的 kernel（cmp 相同）
kernel.release 6.18.65-tb371fc-android16-firststage
源码 /var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a  (6.18.65, 无 EXTRAVERSION)
配置 /var/tmp/ack-61865-build/out/.config:10677  # CONFIG_F2FS_FS_SECURITY is not set
```

### 4.2 可直接复用的已构建 Image：**有**

```
/var/tmp/tb371fc-ack-ufs-fbe.JCvGna/arch/arm64/boot/Image
  49,399,816 B
  sha256 539da87e9cf099c811ae2b224475c2ab0313296aa51b72e434f1d4e2ef675816
（同一份文件另存于 /mnt/d/capture/test-184-ack-ufs-fbe/Image，SHA256SUMS 一致）
```

- 源码：同一个 `kernel_common-c22205f6...` 目录（`source` 符号链接直指 206 的源码树）。
- 版本串：`6.18.65-tb371fc-android16-firststage`，与 206 **完全相同**。
- 与 206 的 `Image` 字节不同（`cmp -l` 统计 **31,390,490** 个字节不同）——正常的重链接结果。

### 4.3 但它**不是单变量**：配置差 5 项

206 的 `.config` 与 candidate A 的 `.config` 全量比对（去注释、去空行、排序）：**0 项修改、0 项删除、5 项新增**：

```
+ CONFIG_F2FS_FS_SECURITY=y            <-- 目标项
+ CONFIG_BLK_INLINE_ENCRYPTION=y
+ CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK=y
+ CONFIG_DM_DEFAULT_KEY=y
+ CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y
```

后 4 项是 inline-crypto / FBE 这一整套特性（另一个变量）。所以：

- 想**立刻**解决 `/data` 挂载问题 → 可以直接用这个 Image（它是本项目 test-184 Android 16 首阶段那条线用的内核，已打包在 `D:/capture/test-184-ack-ufs-fbe/native-boot/boot.img`）。
- 想保持**严格单变量**（只加 `CONFIG_F2FS_FS_SECURITY=y`）→ 必须重编，见 4.5。

### 4.4 只开 `CONFIG_F2FS_FS_SECURITY=y` 是否足够 —— **足够**

Kconfig（`fs/f2fs/Kconfig:65`）：

```
config F2FS_FS_SECURITY
	bool "F2FS Security Labels"
	depends on F2FS_FS_XATTR
	help ...
```

- 只有 `depends on F2FS_FS_XATTR`，**没有 `select`** ⇒ 打开它不会连带打开任何其它选项。
- 206 的配置里 `CONFIG_F2FS_FS_XATTR=y`（:10675）、`CONFIG_SECURITY=y`（:10954）、`CONFIG_SECURITY_SELINUX=y`（:10962）、`CONFIG_F2FS_FS_POSIX_ACL=y`（:10676）**已经全部满足**。

四处 `#ifdef CONFIG_F2FS_FS_SECURITY` 的作用（就是你点名的那三处 + 一处声明）：

| 位置 | 作用 | 缺它会怎样 |
|---|---|---|
| `fs/f2fs/xattr.c:138` | `f2fs_init_security()` → `security_inode_init_security()` | 新建 inode 不打 SELinux 标签 |
| `fs/f2fs/xattr.c:200` | `f2fs_xattr_handler_map[F2FS_XATTR_INDEX_SECURITY]` | `f2fs_xattr_prefix()` 找不到 security 前缀 |
| `fs/f2fs/xattr.c:209` | `f2fs_xattr_handlers[]` 里加入 `&f2fs_xattr_security_handler` | **关键**：`sb->s_xattr`（`fs/f2fs/super.c:5319`）少了 security handler |
| `fs/f2fs/xattr.h:160` | `f2fs_init_security()` 的声明 / 否则退化为返回 0 的 stub | 同上 |

失败链（与实测 `mount(2)` 返回 95 完全吻合）：

```
fs/f2fs/super.c:5319   sb->s_xattr = f2fs_xattr_handlers;   /* 数组里没有 security handler */
security/selinux/hooks.c:513  sb_check_xattr_support()
  -> hooks.c:534  __vfs_getxattr(root, root_inode, XATTR_NAME_SELINUX, NULL, 0)  == -EOPNOTSUPP
  -> hooks.c:537  pr_warn("SELinux: (dev %s, type %s) has no security xattr handler")
  -> goto fallback -> hooks.c:550 security_genfs_sid("f2fs", "/", SECCLASS_DIR, &sid)
       (security/selinux/ss/services.c:2828 -> __security_genfs_sid，f2fs 不在 genfs 表里) -> 非 0
  -> hooks.c:549  return -EOPNOTSUPP;
security/selinux/hooks.c:570  sb_finish_set_opts() 把该错误返回给挂载调用者
=> mount(2) 返回 -1 / errno 95 (EOPNOTSUPP)
```

⇒ **只开 `CONFIG_F2FS_FS_SECURITY=y` 就足够**，不需要额外改 `CONFIG_F2FS_FS_XATTR`、`CONFIG_SECURITY_SELINUX` 或任何 `XATTR_*` 符号。

补充提醒（非构建问题）：打开后 `/data` 上**已有的**文件仍然没有 `security.selinux` 标签（新标签只对新建 inode 生效），需要 Android 侧做一次 relabel；这不影响挂载本身。

### 4.5 若要重编：确切命令序列与工作量估算（**本次未执行编译**）

工具链（与 206 一致，实测存在）：

- clang：`/usr/lib/llvm-21/bin/clang`（Ubuntu clang 21.1.8），LLD 21.1.8
- `CONFIG_LTO_NONE=y`、`CONFIG_DEBUG_INFO=y`
- `nproc = 20`；`ccache` **未安装**；`pahole` 缺失（206 的构建日志里已注明「缺失工具: pahole」）

命令序列（严格单变量，复制 206 的 out 目录做增量）：

```bash
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
out=/var/tmp/tb371fc-f2fssec-out

# 1) 复制 206 的 out 目录（保留所有 .o 与 .cmd，以便增量）
cp -a /var/tmp/ack-61865-build/out "$out"

# 2) 只打开一个符号
cd "$src"
"$src/scripts/config" --file "$out/.config" --enable F2FS_FS_SECURITY

# 3) 让 kconfig 收敛依赖
make -C "$src" O="$out" olddefconfig
grep -n 'CONFIG_F2FS_FS_SECURITY' "$out/.config"     # 期望：CONFIG_F2FS_FS_SECURITY=y
# 回归检查：与 206 的配置相比应当只多这一行
diff <(grep -vE '^# ' /var/tmp/ack-61865-build/out/.config | grep -v '^$' | sort) \
     <(grep -vE '^# ' "$out/.config" | grep -v '^$' | sort)

# 4) 编译（Image + modules；模块内容不变，但一并跑更保险）
PATH=/usr/lib/llvm-21/bin:$PATH \
make -C "$src" O="$out" -j20 Image modules

# 5) 取产物并核对
sha256sum "$out/arch/arm64/boot/Image"
```

若不想动 206 的 out 目录，可完全从零建一个新的 `O=` 目录（用 206 的 `.config` 作起点），代价见下面的时间估算。

**工作量估算（依据本机实测时间戳，不是猜测）**：

| 场景 | 实测耗时 | 证据 |
|---|---|---|
| candidate A **从零**全量构建（新 `O=` 目录） | **约 21 分钟** | `.config` 16:07:56 → `Image` 16:29:07（2026-12-03），期间 `fs/f2fs/xattr.o` 16:08:29、`fs/ext4/xattr.o` 16:18:33 均匀分布 ⇒ 全部重编 |
| 206 上一次**增量**构建 | 约 7 分钟 | `out/.config` 2026-12-02 16:06:58 → `Image` 16:14:07 |

⚠️ 重要：kbuild 里 `include/generated/autoconf.h` 是几乎所有 `.o` 的依赖，**改任何一个 `.config` 符号都会让它变化，从而让绝大多数对象重编**。所以即使只开 1 个选项，也**不要按“几分钟的增量”来规划**，应按 **≈ 20–25 分钟（`-j20`）** 预算；复制 out 目录只能省掉 host 工具和未受影响的少数目标。

打包成 boot image 时，**只有 `kernel` 换掉**（DT / ramdisk / cmdline 保持 211 不变），即可得到第四个单变量变体；`mkbootimg` 参数与 211 完全一致。

---

## 5. 产出文件清单（全部位于 `D:\capture\test-211-dtb-metadata-byname\`）

| 文件 | 说明 |
|---|---|
| `test-211.img` | 变量 A：DT metadata `dev` 修正 |
| `test-211m.img` | 变量 B：initramfs ACK211 早期标记 |
| `test-211e.img` | 变量 C：cmdline 前置 `earlycon` |
| `SHA256SUMS` | 三个镜像的 SHA-256（含用途注释），已 `sha256sum -c` 自检通过 |
| `inspect.json` | 三个镜像的 `inspect-boot-v2.py` 汇总结果 |
| `inspect-test-211.json` / `inspect-test-211m.json` / `inspect-test-211e.json` | 单镜像版本 |
| `dtb-content-diff-206-vs-211.txt` | **206 → 211 的 DTB 内容级 diff**（0 删 / 6 增，逐行断言 PASS） |
| `dtb-content-diff-208-vs-211.txt` | **208 → 211 的 DTB 内容级 diff**（1 删 / 1 增，即 dev 值） |
| `expected-added-206-vs-211.txt` | 期望新增的 6 行内容（逐行比对基准） |
| `expected-removed-208-vs-211.txt` / `expected-added-208-vs-211.txt` | 期望改动行基准 |
| `boot-header-diff-206-vs-211.txt` | 211 与 206 的 header 归一化 diff（**空文件 = 除 dtb size 外完全一致**） |
| `boot-header-diff-211-vs-211e.txt` | 211 与 211e 的 header 逐字段对照表 |
| `expected-cmdline-211e.txt` | 211e 的期望完整命令行（540 字符） |
| `unpack-211.log` / `unpack-211m.log` / `unpack-211e.log` | 三个镜像的 `unpack_bootimg` 头部日志 |
| `ramdisk-cpio-diff-211-vs-211m.txt` | ramdisk cpio 逐成员 sha256 对照（只有 `init` 变） |
| `init-211m-patched.txt` | 打上标记代码的 `/init` 全文 |

构建/工具脚本（会话工作区，非产出目录，仅供复现）：
`build-211.sh`、`build-211m.sh`、`build-211e.sh`、`finalize.sh`、`dtbdiff.py`、`cpio-replace.py`、`cpio-manifest.py`、`patch-init.py`、`ack211-marker-block.sh`。

---

## 6. 声明

- 全程**未连接设备**，未执行 `adb` / `fastboot`，未刷写、未擦除、未重启、未切槽。
- 仓库 `TB371FC-ack156-qualification` **只读**访问，未修改其中任何文件。
- 所有产物仅落在 `D:\capture\test-211-dtb-metadata-byname\`（临时工作目录在 `/var/tmp/tb371fc-211*`）。
