from pathlib import Path
from datetime import datetime
import hashlib
base=Path("TB371FC-A17-LONG-RUN-V3.1.md")
t=base.read_text(encoding="utf-8")
out=Path("TB371FC-A17-LONG-RUN-V3.1-LIVE.md")
def change(old,new):
    global t
    assert t.count(old)==1,old
    t=t.replace(old,new)
change('2026-12-13 01:18',datetime.now().strftime('%Y-%m-%d %H:%M'))
t=t[:t.index('**下一步')]+"""**从 M1 Thermal AIDL V3 继续。** USB01 已写入并精确回读，禁止再次 apply。上次 Android 启动 `0898f68d-3443-496d-a160-a4054b4a1495`，已开机解锁，早挂载 7 ms。实测 USB 服务在线，温控框架 `HAL Ready: false`。先核实设备、供电与当前镜像，再做温控。主机时间、boot_id、uptime 配对，不能用平板日期推断先后。若实际版本不同，按已验证新证据替换本节再继续。

"""+t[t.index('- 本机工作树'):]
change('已验 vendor_a，USB 单步回退包','上一版 vendor_a，USB 单步回退包')
change('待验 vendor_a，未刷','当前 vendor_a，USB AIDL')
change('仅使用可追溯至该镜像或已验 `cddf4165…` 的通过链。','保留已验派生链，禁止把历史基底当当前包。禁用仅放行 sde 的 `5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77`。')
change('严禁擦除','禁止 Android 启动后执行 `blockdev --setrw`。严禁擦除')
change('和 `collab/aosp17-qpr2-offline-prep@c084dc7f0`','、`collab/aosp17-qpr2-offline-prep@c084dc7f0` 和 `release/6.18-preview-v1@a75795364`。注意 `d216aa2d` 的黑屏循环。`codex/coloros17-port@8e4a83326` 只借审计方法，`experiment/kgsl-618-vendor-test@d1c327b3b` 只查配置、固件与策略缺口')
t=t[:t.index('1. **USB AIDL V4。')] + """1. **USB AIDL V4，仅回归。** `0a6d118ff` 已移除 `vendor.usb-hal-1-2` 的二进制与 rc，3213 项、0 unlabeled。真机 `IUsb/default`、`hal_usb_default`、port0 sink/UFP、`a600000.usb` configured、反向插头与 ADB 恢复已见，详见 `POWER/m1-svc-audit/USB01.md`。留待同一 boot_id 下物理断连通知、另一方向和再次枚举，核 `vendor_sysfs_usb_c` 访问策略。保持 ADB、MTP、UDC。不得用重启冒充热插拔。仅 USB01 回退到 bootctl 这对镜像可用 `python m1-usb01.py rollback`，按门禁核实后手工决定。
""" + t[t.index('2. **Thermal AIDL V3。'):]
change('最近有 24 个 restarting','USB01 快照为 23 个 restarting')
change('无外设就列待验。','无外设就列待验。核 0015、0008、RTC 与 PORTING/64、75、86。同步只读审查 09-audio 的 TFA98xx MTP 保护，不写 MTP。')
change('1. **先 vendor_a。**','1. **先 vendor_a。** 先完成下条四个文件的差异核查与迁移，一次生成同一候选。')
change('## 7. M4 硬件逐项验收','- **05-usb、11-bluetooth。** 在 M3 补齐 DWC3 0013、PS5169 0016 与 `ba9d898c`、snd-usb-audio、AF_BLUETOOTH 与命名空间，回归 ADB、Wi-Fi 与蓝牙。核 QSEECom ION heap 27/19 保护。实物联测见 M4。\n\n## 7. M4 硬件逐项验收')
change('核 DWC3 0013、PS5169 0016 与 `ba9d898c`。测','沿用 M3 已验输入。测')
change('及 0012/0017/0018/0020/0021','和 `6261c8fed`、`82754c2f8`、`26f59a6ef`、`49f17ef01`、`aeabdd8e6` 及 0012/0017/0018/0020/0021')
change('禁止批量停服务。','留存位数、原始报错、消费者以及 M1/M2/M4 归属。禁止批量停服务。')
change('4. **旧 android-guard','4. **旧 android-guard')
change('只移植缺失','禁止退回 A16、R108、TF、NCM 或 kexec。只移植缺失')
change('5. **真机回归。**','5. **真机回归。**')
t=t.replace(' 、`collab','、`collab')
assert t.count("唯一续跑记录")==1 and '待验 vendor_a，未刷' not in t and 'USB 候选写入' not in t
assert all(x in t for x in ['M1','M2','M3','M4','M5','M6','92 个','严禁','25%','5cffe686','01-memory','02-display','03-input','04-power','05-usb','06-storage','07-venus','08-camera','09-audio','10-biometrics-stylus','11-bluetooth','12-board'])
out.open("x",encoding="utf-8",newline="\n").write(t)
print(out,len(t.splitlines()),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
