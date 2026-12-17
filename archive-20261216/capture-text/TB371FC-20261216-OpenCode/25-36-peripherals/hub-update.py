import subprocess, sys
HUB = r'D:\TB371FC-Project\hub.py'
EVID = r'D:/capture/TB371FC-20261216-OpenCode/25-36-peripherals/peripherals-offline-audit.md'
items = [
 ('25', '离线核对 #25 前后摄：已有 Camera AIDL provider/rear/front 私有件与入口记录；缺冷首开/二次打开/CCI/对焦/白平衡/录像时序/前后切换/元数据/真实应用证据，需实体摄像头与授权，不采私人画面'),
 ('26', '离线核对 #26 闪光灯：FLASH_TYPE_REG 读 -19、双驱动名不证明占用，需实际装配/PMIC SID/基址/类型/regmap与硬件实测；禁止无人点灯/强写寄存器，保持不改驱动'),
 ('27', '离线核对 #27 人脸：仅单前摄入口/离线idmap证据，无IFace/A17人脸服务实证；禁止虚拟HAL/伪造强度/采集人脸，需专项授权与合法可分发引擎，明确受阻'),
 ('28', '离线核对 #28 USB-C音频：数字USB Audio/被动模拟Type-C/HDMI音频分开，产品有USB音频策略；缺实体耳机/转接/HDMI音频通路/音量路由/拔插/熄屏验证，不播声音下不能替代通路验收'),
 ('29', '离线核对 #29 蓝牙：bluetooth-service运行，BT/Wi-Fi共存与HID/BLE边界需分开；缺服务OFF/控制器缺失区分、hci0/BT Linux/BLE/A2DP/HID/并发/睡醒回归，需真实外设现场'),
 ('30', '离线核对 #30 microSD/exFAT：SD02已验58.2GiB原卡保留8GiB FAT首分区、开机识别、解锁后PUBLIC/MOUNTED/VISIBLE_FOR_WRITE、FUSE/ExternalStorageProvider、SDHCI模块与vold匹配、exFAT驱动/fsck/mkfs；缺热插拔/真实exFAT卡/重分区吞吐/休眠/性能与storaged AVC，不得格式化或读私人文件'),
 ('31', '离线核对 #31 手写笔：Touch02有NT36523/CTN730输入节点与休眠恢复记录；缺压感/掌拒/侧键/旋转/拾笔唤醒/充电与真实手写应用，禁止注入代替真实笔，需实体笔现场'),
 ('33', '离线核对 #33 USB SuperSpeed：既有记录USB high-speed，产品含QMP/PS5169/typec路径；缺实体主机/线材/端口与PHY/tcpm/3.0枚举对照，不靠改角色/写寄存器，依赖硬件现场'),
 ('34', '离线核对 #34 MTP/PTP：无当前真实MTP/PTP文件交换证据；缺授权安全测试文件双向传输、PTP模式切换、断开重连、锁屏权限，不读私人数据，需主机现场授权'),
 ('35', '离线核对 #35 USB网络共享：无USB tethering实际主机联网/驱动绑定证据；缺主机RNDIS/NCM枚举/DHCP/路由/DNS/HTTPS/熄屏与断开恢复，需主机与授权'),
]
for tid, msg in items:
    def run(args):
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', HUB] + args, capture_output=True, text=True, encoding='utf-8', errors='replace')
        lines = [x.strip() for x in p.stdout.splitlines() if x.strip()]
        return lines[-1] if lines else ''
    rev = run(['claim', tid, 'OpenCode-1216-A', '--result', msg, '--evidence', EVID])
    print(tid, 'claim', rev)
    n = run(['note', tid, 'OpenCode-1216-A', rev, '--result', msg, '--next', '等待用户安全现场/实体外设/专项授权；保持现状不改代码配置，禁止无人拍摄/闪光/私有数据/格式化/热插拔', '--evidence', EVID])
    print(tid, 'note', n)
    l = run(['leave', tid, 'OpenCode-1216-A', rev, '--phase', 'blocked', '--result', '离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked', '--next', '需现场/专项授权；保持当前产品配置与隔离候选不刷写', '--evidence', EVID])
    print(tid, 'leave', l)
