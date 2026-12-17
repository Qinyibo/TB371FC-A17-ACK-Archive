from pathlib import Path
import json,hashlib,time
d=Path('m1-btf-01')
tag='perfetto122'
h='37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e'
l=d/(tag+'-live')
b=d/('boot-'+tag+'.img')
with b.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h
assert h==(l/'boot-readback').read_text().split()[0]
assert (l/'status').read_text().splitlines()[1:7]==['1','running','running','3','1','RUNNING_UNLOCKED']
assert (l/'cpustats-progress.log').read_text().count(' consumer=')==8
bid=(l/'early').read_text().splitlines()[0]
assert bid in (l/'cpustats-progress.log').read_text()
p=Path('TB371FC-A17-LONG-RUN-V3.1-LIVE.md')
s=p.read_text(encoding='utf8')
i=s.index('## 1. 唯一续跑记录')
j=s.index('- M2 以',i)
s=s[:i]+'''## 1. 唯一续跑记录 · 北京时间 '''+time.strftime('%F %T')+'''

**M1 收尾。** 机内 UFS 直启，`boot_id='''+bid+'''`。Bootloader reboot 至 ADB 25.719 秒，早挂载 3 ms，用户 0 已解锁，A 槽成功，41 路传感器、Wi-Fi IPv4、蓝牙 ON、USB UFP、温控在位。按主机时间、boot_id、uptime 配对。

**已验**　`24c87f97c` 保留原生 cpustatsd 并启用模块兼容的 vmlinux BTF，锁定 pahole 1.22。`ed78d574074cbb704b54c1a14573d06d1ba3f4fe` 内建 VSOCKETS。traced PID 1418，2.5 秒真实 trace 每核 13 样本。cpustatsd PID 1397 稳定 60 秒，八核生产与消费位置全增长。见 `POWER/m1-btf-01/perfetto122-live/`。仍有 fuseMedia、dmabufStats 加载错误及 21 个重启服务。全局 permissive。

**下一步**　实机索引 2 的 DTBO 不含 PM8150B。ramdisk 的 tb371fc_pmic2_pd.ko 运行时加 pmic@2 和 Type-C。先核静态 DTS 及真实 VBUS 的依赖，禁止和旧模块重复注册。电脑口临时关泵，外部 PD 未验。同步按入口清理重启服务。
'''+s[j:]
s=s.replace('28%、3806 mV','28%、3815 mV').replace('retry=6 / 3788 mV','retry=6 / 3794 mV')
s=s.replace('|当前 boot_a，原生 BTF|','|当前 boot_a，原生 Perfetto|'+chr(96)+'POWER/m1-btf-01/boot-perfetto122.img'+chr(96)+' · 64,135,168|'+chr(96)+h+chr(96)+'|\n|上一个 boot_a，原生 BTF|').replace('|上一个 boot_a，UFS 修复|','|历史 boot_a，UFS 修复|')
t=s.index('若仅回退 native122')
s=s[:t]+'若仅回退 perfetto122，确认门禁后用 `fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261212-POWER-01/m1-btf-01/boot-native122.img`。'+s[s.index('禁止自动回滚',t):]
assert (l/'trace02.log').read_text().count('samples=13')==8
assert s.count('|当前 boot_a')==1 and s.count(h)==1
tmp=p.with_suffix('.tmp')
with tmp.open('x',encoding='utf8',newline='\n') as f:f.write(s)
tmp.replace(p)
with (d/'perfetto122-accepted.json').open('x') as f: json.dump(dict(sha256=h,bytes=b.stat().st_size,boot=bid),f)
print(len(s),bid)
