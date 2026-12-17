# #25–#36 外设、存储与 USB 体验 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号）
- 类型：纯离线证据/配置核对；未操作设备、未触发拍摄/闪光/语音/私有数据/格式化/热插拔。
- 证据：V3.8 #25–#37 条目；`D:/capture/TB371FC-20261215-P0/Prime01-Gemini.md`、`Touch02-Gemini.md`、`SD02-Gemini.md`、`Face01/`、`P1V*`、`USB3/`、`System-USB-ANR/`、`Night-1216-0237/Recheck/`；产品 `aosp17/device/lenovo/tb371fc/{device.mk,rootdir/fstab.tb371fc,camera/,fingerprint/,usb/,venus/}`；当前设备镜像记录 QMP01+PNO01+MEDIA32。

## 逐项核对与缺口

| 题号 | 已核事实/边界 | 仍缺的决定性证据 | 裁定/下一步 |
|---|---|---|---|
| #25 前后摄 | 产品包含 Camera AIDL provider、rear/front 私有件与 CCI/camss 模块；已有前摄/后摄入口与硬件提供者排查记录。 | 冷首开/二次打开、CCI/对焦/白平衡/录像时序、前后切换、元数据及真实应用；需实体摄像头与授权，不采私人画面。 | 保持现状；需安全现场/授权，不能用无人静态检查宣称通过。 |
| #26 闪光灯 | V3.8 记录 `FLASH_TYPE_REG` 读返回 -19；`tb371fc-torch-led` 与 `leds-qcom-flash` 同名/双重驱动不能证明占用；需核实际装配、PMIC SID/基址/类型/regmap。 | 实机温控/电流/闪光硬件验证与驱动匹配证据；禁止无人点灯、强写寄存器。 | 保持不点灯、不改驱动；等待硬件/安全现场。 |
| #27 人脸 | 仅有单前摄、入口与离线 idmap/资源映射证据；当前系统 face 服务/IFace 无实证，禁止虚拟 HAL/伪造强度和录制生物数据。 | 明确专项授权、可分发引擎/安全路径与真人录入/验证；不采集人脸、不修改凭据。 | 明确受阻（隐私/专项授权）；保持系统能力缺口，不虚报支持。 |
| #28 USB-C 音频 | 数字 USB Audio、被动模拟 Type-C、HDMI 音频是不同通道；产品包含 USB 音频 VINTF/策略。 | 实体 USB-C 耳机/转接头/HDMI 音频与音量路由/拔插/熄屏验证；不播放声音的无声能力核对不能替代听感/通路验证。 | 保持配置；依赖外设与现场授权。 |
| #29 蓝牙 | 运行态 bluetooth-service 运行，BT/Wi-Fi 共存与 HID/BLE 边界需分开；产品有 bluetooth_service、bt_firmware 与 RF 权限边界。 | 服务 OFF/控制器缺失分开、hci0/BT Linux、BLE、A2DP、HID、Wi-Fi 并发与睡醒回归；需要真实外设/现场。 | 保持现状；仅回归保护，等待外设/现场。 |
| #30 microSD/exFAT | SD02 记录 58.2 GiB SDXC 原卡保留 8 GiB FAT 首分区，开机识别、解锁后 PUBLIC/MOUNTED/VISIBLE_FOR_WRITE、FUSE/ExternalStorageProvider；含 `CONFIG_MMC_SDHCI_MSM=m`、vold 控制器匹配与 `encryptable=userdata`；exFAT 驱动/fsck/mkfs 已核。 | 热插拔、真实 exFAT 卡、重新分区/整卡吞吐、休眠恢复、enforcing、storaged `mmcblk0/stat` AVC；不得格式化或读私人文件。 | 保留已验公共卷结果；需安全现场/卡与授权，不能宣称 exFAT/热插拔通过。 |
| #31 手写笔 | `Touch02` 记录 NT36523 驱动/CTN730 与触控、笔输入节点在亮屏后枚举；Touch02 验证了面板/触控休眠恢复，不代表笔体验。 | 压感、掌拒、侧键、旋转、拾笔唤醒、充电状态与真实手写应用；不得用注入代替真实手写笔。 | 保持驱动现状；需实体笔与现场/授权。 |
| #32 POGO 键盘 | 已验：键盘打字/触控板输入通过；板级 `224daabf4`/detach 补丁已提交；旧 `/data/misc` Hall 不参与。仅做回归保护，不重复改码。 | 合盖属 #HALL；热插拔/磁吸分离重连按回归清单。 | 已验；仅回归，不重复改码。 |
| #33 USB SuperSpeed | 既有记录显示当前 USB high-speed；产品含 QMP combo/PS5169/typec 路径；历史未协商 SuperSpeed。 | 实体直连主机/线材/端口、QMP/PS5169/PHY/tcpm 状态与 3.0 枚举对照；不靠改角色/强写寄存器。 | 保持现状；依赖硬件/现场，与 #03/#04 分开。 |
| #34 MTP/PTP | 系统含 USB 服务/文件传输基础能力，但无当前真实 MTP/PTP 交换证据。 | 主机端授权后安全测试文件的双向传输、PTP 相机/文件模式切换、断开/重连与锁屏权限；不读私人数据。 | 保持现状；需主机/现场授权。 |
| #35 USB 网络共享 | 系统网络/USB 服务存在，但无 USB tethering 实际主机联网/驱动绑定证据。 | 主机端 USB RNDIS/NCM 枚举、DHCP/路由/DNS/HTTPS、熄屏与断开恢复；需主机与授权。 | 保持现状；需主机/现场授权。 |
| #36 HDMI/DP | 已有带坞 DP 现场与 v2 隔离回滚补丁（见 `36-hdmi/dp-ctrl-v2-result.md`）；未上机。 | #04/#36 安全条件、带坞 DP 训练失败日志与回退验证。 | 保留 v2 隔离候选，继续受阻待现场。 |

## 离线裁定

- #25/#26/#27/#28/#29/#30/#31/#33/#34/#35 均没有当前可独立离线落地的代码或配置修改；已有证据只覆盖局部（#30 公共卷挂载、#31 休眠恢复中的输入节点枚举、#32 键盘已验、#36 隔离补丁），不能外推到完整体验。
- 所有硬件/隐私/主机交互项按受阻记录：不无人拍摄/闪光/读私人数据/格式化/热插拔/诱发链路切换，不修改产品树。等待用户安全现场、实体外设或专项授权；必要时保持静默只读采集。
- 报告归档 `D:/capture/TB371FC-20261216-OpenCode/25-36-peripherals/peripherals-offline-audit.md`，已同步 hub。
