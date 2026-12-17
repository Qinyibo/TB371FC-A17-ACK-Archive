from pathlib import Path
import json,time,hashlib
d=Path('m1-pmic-01')
l=d/'static01-live'
b=d/'boot-static01.img'
h='7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191'
bid=(l/'early').read_text().splitlines()[0]
assert (l/'boot-readback').read_text().split()[0]==h==hashlib.sha256(b.read_bytes()).hexdigest()
assert (l/'status').read_text().splitlines()[1:7]==['1','running','running','7','1','RUNNING_UNLOCKED']
assert (l/'state3').read_text().splitlines()[-2:]==['up','1']
p=Path('TB371FC-A17-LONG-RUN-V3.1-LIVE.md')
s=p.read_text(encoding='utf8')
s=s[:s.index('## 1. 唯一续跑记录')]+'''## 1. 唯一续跑记录 · 北京时间 '''+time.strftime('%F %T')+'''

**M1 收尾。** 机内 UFS 直启，`boot_id='''+bid+'''`，早挂载 7 ms，A 成功，用户 0 已解锁，41 个传感器、蓝牙 ON、USB UFP、温控 Ready。首扫未命中保存的 AP，唤醒并重扫后自动 IPv4，ping 域名 2/2。单独复测首扫。全局 permissive。

**已验**　`24c87f97c` 保留原生 cpustatsd，锁定 pahole 1.22，`ed78d5740` 内建 VSOCKETS。见 POWER/m1-btf-01/perfetto122-live/。本轮 `10affaecaec5c60b2f4702df877b409ad918c841` 用静态 PM8150B 节点移除 pmic2_pd 动态模块。见 POWER/m1-pmic-01/static01-live/。ADC5 的 usb_in_v_16_input 已按比例输出 4934944 µV，不再乘 16。通道 7 仍是电压。熄屏净充。USB 默认模式，PPS 仅 RAM 关闭，重启需复核。启动有两次 TCPM hard reset，外部 PD 未验。

**下一步**　收口安全保护与 21 个重启服务，按 M2 迁移物理 vendor，核实 qseecomd 的真实入口。fuseMedia 与 dmabufStats 单独治理。
'''+s[s.index('- M2 以'):]
s=s.replace('28%、3815 mV','29%、3817 mV').replace('retry=6 / 3794 mV','retry=6 / 3796 mV').replace('，熄屏净充，PPS 仅本次内存关闭。','。')
s=s.replace('|当前 boot_a，原生 Perfetto|','|当前 boot_a，静态 PM8150B|`POWER/m1-pmic-01/boot-static01.img` · 64,135,168|`'+h+'`|\n|上一个 boot_a，原生 Perfetto|').replace('|上一个 boot_a，原生 BTF|','|历史 boot_a，原生 BTF|')
s=s.replace('仅回退 perfetto122','仅回退 static01').replace('m1-btf-01/boot-native122.img`。禁止','m1-btf-01/boot-perfetto122.img`。禁止')
assert s.count('|当前 boot_a')==1 and s.count(h)==1
tmp=p.with_suffix('.tmp')
with tmp.open('x',encoding='utf8',newline='\n') as f:f.write(s)
tmp.replace(p)
with (d/'static01-accepted.json').open('x') as f:json.dump(dict(sha256=h,bytes=b.stat().st_size,boot=bid),f)
print(len(s),bid)