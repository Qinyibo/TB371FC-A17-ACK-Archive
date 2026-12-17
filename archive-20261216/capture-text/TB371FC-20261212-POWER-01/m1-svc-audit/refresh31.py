from pathlib import Path
from datetime import datetime
import hashlib,re
p=Path("TB371FC-A17-LONG-RUN-V3.1-LIVE.md")
assert hashlib.sha256(p.read_bytes()).hexdigest()=="4ee11bf9f69f6cfdf52413a2700b5a7740443c5739131c8e968f544f789dc6f2"
s=p.read_text(encoding="utf8")
s=s[:s.index("## 1.")]+"## 1. 唯一续跑记录 · 北京时间 "+datetime.now().strftime("%Y-%m-%d %H:%M")+"""

**M1 收尾，M2 有一项架构冲突待机主裁定。** 当前 Android 从机内 UFS 启动，`boot_id=df3ee2c4-7415-42c1-b6b8-01ba4d0af513`，ADB 在线，用户 0 已解锁，A 槽成功，早挂载 4 ms。按主机时间、boot_id、uptime 配对。已验 USB01 和 Thermal01 不得重复刷入。

**断点**　实机 `cpustatsd` 来自 `/system/etc/init/cpustats.rc` 和 `/system/bin/cpustatsd`。BPF 已加载标志为 1，进程却找不到各 CPU 的 ringbuf，5 秒左右重启。旧验收脚本第 103 行将同名 AOSP 服务也判为退役。只改 vendor 无法移除此系统服务，当前禁止写 system。按机主裁定选一条，未裁定前不改验收和启动链。

- **A（建议）** 保留 AOSP 服务。追查 BPF 对象、加载日志、内核配置与真实挂载路径。旧名单只排除退役的厂商入口，单独要求系统服务稳定运行、八核事件可读、无重启。若必须修改 system，仍需另行授权。
- **B** 保留“同名服务一律不存在”标准，在下一次获批的完整 AOSP 产品构建中从源头移除该组件并验证统计功能影响。此时 M2 不能判全绿。两条路线都禁止叠挂、停服务或掩盖报错。
- 证据在 `POWER/music02/thermal01-services/{cpustats-source.log,services.tsv,abi.tsv}`。复查 `getprop init.svc.cpustatsd` 和 `logcat -d -s cpustatsd:E`。新证据替换本节，不能把待决建议当授权。

"""+s[s.index("- 本机工作树"):]
s=s.replace('3763 mV','3770 mV').replace('随后检查电量 25%。','上次 MM8013 为 25%、3784 mV，熄屏净充，PPS 仅本次内存关闭。')
s=s.replace('上一版 vendor_a，USB 单步回退包','历史 vendor_a，Boot Control').replace('当前 vendor_a，USB AIDL','上一个 vendor_a，USB01，温控回退包')
i=s.index('\n\n- `99a0')
s=s[:i]+"""
|当前 vendor_a，Thermal01|`POWER/m1-svc-audit/vendor-thermal01.img` · 558,559,232|`95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d021c3e28ab7`|"""+s[i:]
s=s.replace('、`collab/aosp17-qpr2-offline-prep','、`collab/aosp17-qpr2-offline-prep').replace('6` 、','6`、')
s=s.replace('仅 USB01 回退到 bootctl 这对镜像可用 `python m1-usb01.py rollback`，按门禁核实后手工决定。','')
s=s.replace('2. **Thermal AIDL V3。** 从 `POWER/m1-svc-audit/Thermal.cpp` 和冻结接口继续。只读探针已读 26 温区、5 个降频设备，框架仍曾报 `HAL Ready: false`。先验稳定枚举、无效值、回调顺序与注销，单点缺读不能截断其他传感器更新。','2. **Thermal AIDL V3，保留已验实现。** `b08644024132eac5ccbb1261c18d5e67e695a2ed` 已替换旧 QTI Thermal 2.0 二进制及 rc。真机 HAL Ready 为 true，26 温区、26 组阈值、5 个降频设备，稳定顺序、实名过滤和两类回调注册与注销通过。3214 项、0 unlabeled，回读一致。核 `POWER/m1-svc-audit/THERMAL01.md` 和板级 `thermal/` 源码。真实过温通知、调频动作、单点离线、enforcing、断电冷启待验。').replace('实名过滤','类型过滤').replace('清除旧 Thermal HIDL 实现。','').replace('验 `android.hardware.thermal.IThermal/default`、`dumpsys thermalservice` 中 HAL Ready 为 true、真实读数变化、回调、限频状态及 AVC。','仅改相关路径时复验 `IThermal/default`、实测读数和 AVC。')
s=s.replace('USB01 快照为 23 个 restarting，历史 11 项缺库。','Thermal01 同一启动窗口 23 个 restarting，13 项有链接器错误。对照 `POWER/music02/services1/services.tsv` 与第 1 节实测。')
s=s.replace('源头清理 per_mgr、per_proxy、cpustatsd、','按第 1 节处理 cpustatsd。源头清理 per_mgr、per_proxy、').replace('上一个 boot_a，GPT 修复','上一个 boot_a，GPT 修复')
s=s.replace('所有 GOLD 禁止覆盖。','所有 GOLD 禁止覆盖。当前 Thermal01 → USB01 仅在同机 TWRP 核完门禁后于 POWER 手动执行 `python m1-thermal01.py rollback`。若仅回退本次 UFS 改动，核对旧包和配套关系后用 `fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261212-POWER-01/boot-control/boot-a17-qti-gpt2.img`。禁止自动回滚或跨级套脚本。')
s=s.replace('同步只读审查 09-audio 的 TFA98xx MTP 保护，不写 MTP。','09-audio 的 TFA98xx MTP 三处防写分支已与实机模块反汇编对照，见 `mtp-objdump.log`。仅模块变更时复核，禁写 MTP。')
s=s.replace('M1 只核当前','M1 只核当前').replace('。\n\n- **05-usb、11-bluetooth','。\n- **05-usb、11-bluetooth')
s='\n'.join(v.rstrip() for v in s.splitlines())+'\n'
assert len(re.findall('^## 1[.]',s,re.M))==1 and s.count("当前 vendor_a")==1
assert all(v not in s for v in ['HAL Ready: false','尚未落盘','尚未刷入','待验 vendor_a','之前的原文','USB 候选写入','仅补必须的兼容依赖'])
assert all(v in s for v in ['92 个','BLE' if False else '11-bluetooth','禁止补旧 HIDL','0 unlabeled','25%','M6','b08644024','0a6d118ff','5cffe686','MTP','enforcing','验收'])
assert len(set(re.findall(r'\b(0[1-9]|1[0-2])-[a-z]',s)))==12
p.write_text(s,encoding='utf8',newline='\n')
print('Lines',len(s.splitlines()),'bytes',p.stat().st_size,'sha256',hashlib.sha256(p.read_bytes()).hexdigest())
