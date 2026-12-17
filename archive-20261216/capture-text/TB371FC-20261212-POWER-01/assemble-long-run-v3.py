from pathlib import Path
import hashlib
core=Path('<HOST-HOME>/.codex/attachments/4fedf3a3-39e2-4514-ba2e-a61720b97816/已粘贴的文本.txt').read_bytes()
v=Path('TB371FC-A17-LONG-RUN-V2.md').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(core)=='bb3037080c7b78ee8fbbc7d74f790ee53ef34e715a0a145fc6cde1973dcf7222'
assert sha(v)=='1a8fd141c959ccc3fe7ce127f2bf2918194e5adce20de21b6b8f84b2f1a8864c'
prefix=r"""# TB371FC · AOSP 17 QPR2 长期执行提示词 V3

**整份交给主力 Agent，读到文末再执行。** 主任务、全部功能、验收要求及红线沿用下方原文。后半部分补充协作者进展、12 组硬件清单及逐阶段验收。原文中的“当前”“未刷”“最新 HEAD”和启动顺序记录的是 12 月 12 日的现场。**已完成项只做必要回归，不重复安装。** 以机主最新指令及本机实测为准。遇到时间冲突，先用以下交接快照定位证据，再用当前设备、源码和镜像复核。旧授权、旧电量和旧回滚脚本都不能直接沿用。

## 本轮从这里接手 · 2026-12-13 01:10 北京时间

目标是从机内 UFS 直接启动的 AOSP 17 QPR2 + ACK 6.18.65。保持原文 M1 至 M6 的完整范围。不要为了重做历史实验退回 A16、TF、NCM、R108 或 kexec。只读现场优先，未经核验不重启。下面的时间是交接记录，不代表下一会话仍在线。

- **当前在 M1 收尾。** 最近一次已进入 Android，USB ADB 在线，`sys.boot_completed=1`，用户 0 已解锁。上次采样 24%、3779 mV、净充电，8 个标签正确。这个读数不满足常规刷写门槛。先读电量计和实际供电，低电时只做不涉及写分区的独立工作。手机端时间曾漂移，按主机时间、`boot_id` 和单调时钟配对日志。
- **先核实充电和音乐已有提交，再直接处理重启服务。** 核对 USB、温控、Health 的读数和依赖，比较协作者的 SMB1396 保护。无原装 PD/PPS 头就保留“待外设”，继续 USB / Thermal AIDL 和其他不依赖外设的任务。不要重刷旧电量计或音乐候选，也不要把 `set_active` 当续跑命令。
- **已解决的 P0。** AIDL Boot Control 已自动置成功位，四个早期挂载超时已消除。V2 的 00:20 Fastboot 停机说明和两份旧故障记录仅用于追溯。一次性 `set_active a` 授权已使用，不再执行。禁止手写 GPT、手工标成功、把所有 UFS 子分区放开或在 Android 启动后补 `blockdev --setrw`。
- **优先读的证据。** `POWER` 指 `D:/capture/TB371FC-20261212-POWER-01`。先看 `POWER/boot-control/M1-EARLY-UFS-20261213.md`、仓库 `aosp17/kernel/early-ufs/README.md`、`aosp17/device/lenovo/tb371fc/bootctrl/README.md` 和 `aosp17/kernel/power/m1/README.md`。保留原始日志，不上传含个人信息的文件。

### 最近通过的组合

|对象|位置与字节数|SHA-256|
|---|---|---|
|本机 boot_a，UFS 修复| `POWER/boot-control/boot-a17-early-ufs.img` · 61,390,848 | `affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9` |
|上一个通过的 boot_a，GPT 修复| `POWER/boot-control/boot-a17-qti-gpt2.img` · 61,390,848 | `a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17` |
|配套 vendor_a，AIDL Boot Control| `POWER/boot-control/vendor-bootctl.img` · 555,274,240 | `735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c` |

`boot_a` 已按镜像字节数读回。配套 `vendor_a` 在此次刷 boot 前读回，此轮未改。两次重建新 boot 哈希一致。保留从已验祖先到当前基底的构建链，拒绝黑名单派生物。仅当本轮变更与回滚目标、配套 vendor、序列号和门禁全部匹配时，UFS 变更的单步回滚命令为 `fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261212-POWER-01/boot-control/boot-a17-qti-gpt2.img`。这会退回较慢的挂载路径。禁止自动执行。

|已验范围|本地提交和证据|仍要做什么|
|---|---|---|
|供电基础| `f961a03d7`，MM8013、PM8150B、8 个 TCPM 标签已落盘，电脑 USB 熄屏净充、亮灭屏与百分比同步有记录 | 核对热插拔和重载后的标签、Health AVC、真实 VBUS、停泵回读，原装头另验 |
|应用音频与截图| `75f6aaafd`、`e3d85aa68`、`6b16e1f46`、`386e430b6` | 保留已验功能，复核 MTP 防误写与外设路由 |
|AIDL 与 A 槽| `99a0faf1eeca3e75d73a48a26d10ad641dd7cf08`，两次 Bootloader 重启后 Fastboot 均为 `slot-successful:a=yes`、`retry=6`，主备 CRC 通过 | 更改启动链后回归，仍需区分真正断电冷启 |
|UFS 早期挂载| `8bb688ef76effd4dc7f3ad44bbc244e16d40ac35`，本轮 `boot_id=d6ddf193-cc94-4691-a100-882120f04dd7`，AIDL 回读 1，41 路传感器、BT ON、Wi-Fi IPv4、音频服务和两个 PCM 节点在位 | M2 迁移生效配置并删除重复晚挂载，不能退回四次超时。相机仍枚举 0 个 |

---

## 长期任务原文 · 以下 90 行完整保留

"""
tail=r"""## 本机续跑细则

### M1 的两个真实风险

**供电状态需要测量。** 当前 SMB1396 模块存在充电电流符号与供电节点名称不一致的问题。电脑 USB 下 MM8013 净充为负。核查 `pm8150b-usb` 和 `pm8150b-usb-observed` 的实际属性，确认真实 VBUS 测点。协商目标、输入限流值、图标和充电器铭牌都不能替代实测。当前这次开机在确认电脑默认供电、泵离线后，仅在内存关闭了 PPS 使能，重启会恢复模块默认值。不要把临时参数写成量产修复。电压无效、读数缺失或符号未核实前不启动高功率验证，不改温控阈值。分别记录电脑 USB、USB-A 墙充、C-C PD、PPS，缺少仪表时如实写“功率未验证”。

**服务候选还未装机。** 先读 `POWER/m1-svc-audit/` 的 `UsbPort.cpp`、`Thermal.cpp`、构建脚本和 `thermal-probe.log`。本机只在临时环境执行过只读 `--inspect`，USB 读到 DEVICE / SINK / UFP，温控读到 26 温区、5 个降频设备。不能据此认定 Android 已接入。先核本轮 `dumpsys usb`、`dumpsys thermalservice`、`service list`、`getprop`、linker 和 AVC，再按功能单独打包、单独验收。

- USB 先验真实角色、正反插、断连通知、重新枚举和 ADB 恢复。当前内核只暴露 sink/UFP 时如实报告能力，OTG、DP、音频保持独立待验。核对 `a600000.usb`，不得把旧树的 `a600000.dwc3` 写死。
- 温控先按冻结 AIDL V3 契约核对设备顺序、缺读语义、单点不可用对其他回调的影响、重复注册及 Binder 生命周期。不得用电池冒充 SKIN，不能把读失败写成零。验证框架 HAL Ready、实际读数变化、回调与内核调频状态。旧 limits 服务和 Thermal HAL 分开查消费者，保留真实热保护。
- 服务治理逐项记录服务名、二进制位数、首个缺库或符号、所属 namespace、rc/VINTF/脚本入口、真实消费者和处置。启动时数目随时刻变化，保存同一 boot_id 的计数窗口。禁止通过一次停止进程来宣称修好。

### M2 必须带走这次启动修复

目前生效的 4 个文件仍在 boot 内的旧上层。拆除前比较物理 vendor 和最终可见树中的 `etc/init/hw/init.target.rc`、`etc/init/init.tb371fc.adsp.rc`、`etc/fstab.qcom`、`etc/fstab.tb371fc`。后两者当前是硬链接。保留 `/dev/block/platform/soc@0/1d84000.ufshc` 和对应 sysfs 路径，固件卷用 `/dev/block/by-name/` 配合 `wait,slotselect`。ADSP 读取传感器注册表前只挂一次只读 persist。

- 对照 `POWER/boot-control/ufs-early-return/kmsg`，清理 `init.tb371fc.memfd.rc` 晚到的重建链接和第 17 行重复挂 modem 的 EBUSY，保留有效 memfd 逻辑。核查 `boot-media/start.sh`、FRP 路径与旧 `/firmware` 链接报错。不能删保护或将卷改成可写来消除日志。
- 从 PID 1 的 mountinfo 逐项核对 `sda2 → /mnt/vendor/persist`、`sde4 → /vendor/firmware_mnt`、`sde9 → /vendor/dsp`、`sde5 → /vendor/bt_firmware`，都必须只读。上次写入 1.784 秒，主机监视器启动至 ADB 26.156 秒，含发出 reboot 前的小段准备时间。内核启动后 14.740 秒出现 enable_screen，29.97 秒查到开机完成并解锁。不能把这个采样时刻当作精确桌面可操作耗时。
- 把旧 guard 中确实需要的启动前置条件迁到原生实现，再删过渡入口。验证 GPT 后端需要的父盘和子分区保护、启动成功标记、UFS 持久性、FRP、传感器、蓝牙及音频。移除上层前后都要留证，不能依靠旧上层遮住新 vendor 的错误。

### 开始执行

现在先核实工作树、最新协作者分支、平板状态及上表的已验组合。用一行说明当前卡点，给出差集表增量，随后直接推进第一个未验项。若现场仍和此交接一致，先核电源保护与服务重启根因，优先完成 USB 和温控真实接入。原文充电和音频已验部分只核证据与回归。M2 前保留启动链和单步回退点。遇到同一问题连续两轮失败按原文停手，避免没有新证据的重复刷写。每阶段更新这份提示词开头的状态快照或其独立交接记录，保留原文和历史证据。"""
L=v.decode('utf-8-sig').splitlines()
assert len(L)==103 and len(core.splitlines())==90
replacements={
27:'首轮维护以下差集表，每次只更新变化项。P0 已验功能出现回归时先处理，正常时直接进入 P1。',
31:'|P0|docs/PORTING/84 的槽位问题|AIDL 自动标记已通过，Fastboot 两次成功|启动链变更后查成功位、重试余量和 CRC|',
32:'|P0|12-board 的 UFS 路径|早期挂载 80177 → 3 ms，四卷只读|M2 后复核 PID 1 挂载、耗时与重复挂载日志|',
33:'|P1|04-power 的停泵与 VBUS|基础固化通过，真实 PPS 未验|复查 8 节点、有效电压、电流方向和停泵回读|\n|P1|USB、温控与重启服务|两个只读原型有实机读数，未部署|复查启动日志、服务注册、框架消费者和事件变化|',
55:'以下留作版本追溯。开头的 12 月 13 日快照更新了这些记录。系统 RC9、dtbo_a c1000d95…、旧 Wi-Fi 状态均需现场重读。旧版本回滚脚本仅适用于其明确校验过的那对镜像。',
74:'   历史故障见 POWER/boot-control/M1-AIDL-SDB-STOP.md 和 a17-gpt-auto/hal.txt、syscalls。00:20 的单放行 sde 试验包 5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77（61,390,848 B）仍在更新 xbl_a 所在 sdb 的主 GPT 头时收到 EPERM，触发 Checkpoint commit failed。它只用于定位，禁止选为启动基底。后续修复仅额外放行所需父盘 sdb、sde。当前 97 个块节点中的 92 个仍只读，ro=0 仅 sda、sda11、sda15、sdb、sde。重新核实设备映射后再作判断。旧停机状态已解除，禁止重复补槽。',
75:'2. 将以下旧超时作为回归用例。'+L[74][3:].replace('实测 persist','历史实测 persist'),
}
middle=['','---','','## 增补任务与验收标准 · 与原文一起执行','',L[2],'']
for n in range(7,104):
    line=replacements.get(n,L[n-1])
    if n==58: line=line.replace('AIDL 候选','当前 AIDL 基底')
    if n==67: line=line.replace('|| true','`|| true`').replace('2>/dev/null','`2>/dev/null`')
    if n==51: line=line.replace('<28 4>','`<28 4>`')
    middle.append(line)
out=prefix.encode()+core+('\n'+'\n'.join(middle)+'\n\n'+tail+'\n').encode()
p=Path('TB371FC-A17-LONG-RUN-V3.md')
assert out.count(core)==1
s=out.decode()
assert '当前停 Fastboot' not in s and '成功写回失败' not in s
for n in range(39,52):
    assert L[n-1].replace('<28 4>','`<28 4>`') in s
for term in ['01-memory','02-display','03-input','04-power','05-usb','06-storage','07-venus','08-camera','09-audio','10-biometrics-stylus','11-bluetooth','12-board','M1','M2','M3','M4','M5','M6','0 unlabeled','8bb688ef7','99a0faf1e','Desktop Windowing','tb371fc-ack61865-base-v1.0.0','hardware/tb371fc/series.json','AIDL V7','E B U S Y'.replace(' ',''),'set_active','PPS','pstore','回退命令','二选一方案']:
    assert term in s,term
for n,l in enumerate(L,1):
    if l and l not in s: print('reviewed V2 change:',n,l[:25])
assert all(not line.endswith(' ') for line in s.splitlines() if line not in core.decode().splitlines())
with p.open('xb') as f: f.write(out)
data=p.read_bytes()
i=data.index(core)
assert data==out and data[i:i+len(core)]==core
print(p.resolve(),len(data),len(data.splitlines()),sha(data),'original preserved',len(core),sha(data[i:i+len(core)]))
