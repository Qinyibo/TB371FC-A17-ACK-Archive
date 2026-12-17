# TB371FC / spinel Android 16 · 281 FULL TEST USB R2

**整套测试 ROM、全新安装，会清空测试机的数据；离线验包，未上机验收。** 不要求先刷 281，也不要求某个 Android ROM。要求已解锁 A 槽、兼容 R108 ABL、能实际进入独立 TWRP 3.7.1_12-0、且 super 与项目验证过的 A 槽分区布局一致。若以前的 ROM 改过 super 布局，安装器拒绝，不改分区表、不将就。先验证同机能从 recovery 回真实 Fastboot，准备充足电量和稳定 USB，不要把日用机当测试机。

## 包内文件
`system.img`：LineageOS 23 / Android 16 的 UFS EROFS 系统，从同项目已启动的 186 镜像重建，移除实验 `/adb_keys`，不带上一个开发者的 ADB 授权。  
`vendor.img`：与该 system 配对的 186 UFS EROFS vendor。  
`boot-first-install-a.img`：281 USB R1 候选 + 首次 FBE 初始化的 fstab 允许格式化，**只作第一次安装**。  
`boot-normal-a.img`：281 USB R1 日常验证版；不带 `formattable`。  
`dtbo-a.img`：281 已配对的 274 entry-2（不是其他版本的同名 DTBO）。  
`metadata-empty.ext4`：本次生成的空文件系统，不来自任一真机，不带密钥。首次 vold 在目标设备生成新密钥。  
`vbmeta-test-a.img`：无签名开发测试模板，只用于明确同意关闭该解锁测试设备的验证时。安装器保留该机原记录的 rollback index 字段，不写链上其他分区。   
`SHA256SUMS`：七个镜像；`Install-TB371FC.py`：预检、装机和切 normal；`AI-HANDOFF.md`：测试环境、证据和交接。

## Windows 安装入口

双击 INSTALL.cmd 启动全新安装，仍需现场按提示确认。验证上机首启后，双击 FINISH-TO-NORMAL.cmd 切换防重复格式化的 normal boot。
需要 Python 3.11+ 与 Google Android SDK Platform-Tools（`adb` / `fastboot` 在 PATH）。解压全部文件在本地磁盘，留至少 4 GB 空间保存同机回退件。**另外备份你还需要的整机用户数据，安装器不复制 100+ GB 的 userdata；它留下的 8 KiB 头不能恢复格式化后的用户数据。**

1. 在真实 bootloader Fastboot，仅接目标平板。PowerShell 先验本地文件与设备：
   ```powershell
   python .\Install-TB371FC.py --verify-package
   python .\Install-TB371FC.py --preflight-only
   ```
2. `python .\Install-TB371FC.py` 启动安装器。录入序列号，确认已验证 R108 和同机 recovery。它进 recovery，只读核验并备份会覆盖的 A 槽 system/vendor 原始前缀及完整 boot、DTBO、recovery、metadata、vbmeta；校验逐项读回。若原 vbmeta 未设置开发模式，单独确认才允许更改。再输入设备专用 `ERASE-<serial>`，才开始写入。会写 system_a、vendor_a 的镜像范围，写空 metadata 并准备 userdata 首次初始化，然后在真实 Fastboot 写匹配 DTBO 和首次 boot。**绝不写整个 super、GPT、xbl/abl 等底层分区、recovery 或 B 槽。**
3. 第一次启动完成后，解锁屏幕，在本机确认这个开发者自己的 ADB 主机授权。查看 `sys.boot_completed=1` 且 `ro.crypto.state=encrypted`、`ro.crypto.type=file`，`/data` 为 dm 上的 F2FS。随后运行 `python .\Install-TB371FC.py --finish`，它检查上述条件并单独确认后把 boot_a 换成不带 format 的 normal 版本。若 Android ADB 显示另一条序列标识，使用 `--android-serial <adb标识>`，`--serial` 仍是物理 Fastboot 序列，脚本校验 Android 的设备身份。ADB 没起来时不要跳过检查或重复格式化。
4. 验证 normal 二次启动、USB 授权，测试文件跨重启，再单独做息屏唤醒和拔线冷启。日志分享前去掉序列号、PIN、主机密钥和个人数据。

## 失败停住怎么处理
不要强行删掉校验或修改 GPT。出现中断时保存终端信息，留在能工作的 recovery/Fastboot，不盲目继续重启。回退凭据在解压目录同级的 `TB371FC-backup-…\rollback.json`，只用回退目录里的同机文件。由开发者按记录校验序列、layout、分区容量和本机 SHA，分别恢复所改过的逻辑分区前缀、boot/DTBO、以及确实改过的 vbmeta。**格式化过 userdata 后，旧 Android 数据只能从外部完整备份恢复；不要只回写 8 KiB 头或套用他人的 FBE。** 这版不自动执行回退写入。


本包 system 为 USB R2 版，包含 Android 诊断 gadget 明确绑定主线 UDC 的补丁。不要混用旧包 system。提米线索逐项结论见 USB-R2-AND-TIMI-TRIAGE.md。
