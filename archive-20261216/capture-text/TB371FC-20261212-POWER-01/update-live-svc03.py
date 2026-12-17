from pathlib import Path
import time,hashlib
p=Path('TB371FC-A17-LONG-RUN-V3.1-LIVE.md')
s=p.read_text(encoding="utf8")
def part(first,last,body):
    global s
    lo=s.index(first);hi=s.index(last,lo+len(first))
    s=s[:lo]+body+s[hi:]
d=Path("m2-baseline-01/services")
for name,size,sha in [("boot-rtc01",40935424,"1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5"),("vendor-svc03",555429888,"86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944"),("vendor-svc02",555421696,"81b0b4b2e405600ec1ca423bfe0c868a8800fd9a3168d332dfb71d0ea0db68f9")]:
    f=d/(name+".img")
    assert f.stat().st_size==size
    with f.open("rb") as img:assert hashlib.file_digest(img,"sha256").hexdigest()==sha
part("## 1. 唯一续跑记录","**M2 进行中**","## 1. 唯一续跑记录 · 北京时间 "+time.strftime('%F %T')+"\n\n")
part('**当前**','- 本机工作树','''**当前 RTC01 + SVC03**　`2c8d99a3-e916-4850-b45e-f058f29243ae` 用户 0 解锁、A 成功。TWRP 重启到 ADB 24.015 秒，内核 13.763 秒 boot_completed，早挂载 3 ms。41 路、BT、Wi-Fi、Thermal 和 USB UFP 已复核。ea40f36e7 暂不声明无服务的指纹功能，保留驱动与 HAL，M4 再做完整验收。f0f976cde 退役失效的 DMS、CAS、QTI NN 和 WFD 服务。c052cbb6b 由 AOSP17 构建 vndservicemanager，实机 A17 客户端查到 manager，原系统 vndservice CLI 仍缺 Parcel::print。CapabilityConfigStore 也已注册。见 POWER/m2-baseline-01/services/。

**实机阻塞**　尚有相机 provider 2.4 缺接口库、Widevine CBS_init 缺符号两项重启。禁止伪造接口、恢复旧全局库或删掉保护绕过问题。A17 VintfObject.verifyBuildAtBoot 拒绝 vendor SEPolicy 30.0，框架接受 31.0 起。4210 行 vendor CIL 含 _30_0，不改版本号糊弄；FCM=5 另算。A17 原生 vendor_sepolicy.cil 现有输出仅 1 字节，不能直接替换。M5 从源重建。已观察到 vndservicemanager kmsg 写与 capabilityconfigstore 调试属性读 AVC。

''')
s=s.replace('retry=6 / 3788 mV','retry=6 / 3802 mV').replace('30%、3782 mV（TWRP）','30%、3825 mV（Android）')
s=s.replace('|当前 vendor_a，SVC01|','''|当前 vendor_a，SVC03|`POWER/m2-baseline-01/services/vendor-svc03.img` · 555,429,888|`86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944`|
|上一个 vendor_a，SVC02|`POWER/m2-baseline-01/services/vendor-svc02.img` · 555,421,696|`81b0b4b2e405600ec1ca423bfe0c868a8800fd9a3168d332dfb71d0ea0db68f9`|
|历史 vendor_a，SVC01|''').replace('|上一个 vendor_a，M2V01|','|历史 vendor_a，M2V01|')
part('当前组合 RTC01 + SVC01。','禁止自动回滚或跨级套脚本。','当前组合 RTC01 + SVC03。上一个实测组合 RTC01 + SVC02。仅同机 TWRP 核实门禁后从 POWER 执行 `python -B m2-svc03.py rollback`。M2B02 只与 M2V01 验过，严禁与新 vendor 混刷。')
assert s.count('|当前 boot_a')==s.count('|当前 vendor_a')==1
assert s.count('86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944')==1
t=p.with_suffix('.next')
with t.open('x',encoding='utf8',newline='\n') as f:f.write(s)
t.replace(p)
print(len(s))