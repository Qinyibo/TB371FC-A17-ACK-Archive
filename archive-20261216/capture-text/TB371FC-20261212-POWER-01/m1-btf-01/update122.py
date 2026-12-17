from pathlib import Path
import json,hashlib,time
d=Path('m1-btf-01')
tag='native122'
h='a8d4f0328b0c3e3361035fefc44d6d9b81de6ad95ab7de281d7ffd5eec96a66e'
l=d/(tag+'-live')
b=d/('boot-'+tag+'.img')
with b.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h
assert h==(l/'boot-readback').read_text().split()[0]
assert (l/'status').read_text().splitlines()[1:7]==['1','running','restarting','6','1','RUNNING_UNLOCKED']
assert (l/'cpustats-progress.log').read_text().count(' consumer=')==8
bid=(l/'early').read_text().splitlines()[0]
assert bid in (l/'cpustats-progress.log').read_text()
p=Path('TB371FC-A17-LONG-RUN-V3.1-LIVE.md')
s=p.read_text(encoding='utf8')
i=s.index('## 1. 唯一续跑记录')
j=s.index('- M2 以',i)
s=s[:i]+'''## 1. 唯一续跑记录 · 北京时间 '''+time.strftime('%F %T')+'''

**M1 收尾。** 机内 UFS 直启，`boot_id='''+bid+'''`。主机重启至 ADB 25.968 秒，早挂载 6 ms，用户 0 已解锁，A 槽成功，41 路传感器、Wi-Fi IPv4、蓝牙 ON、USB 和温控在位。按主机时间、boot_id、uptime 配对。USB01 和 Thermal01 只回归。

**已验**　`24c87f97c699ae8bf3e8a68fd4e7ef5db7d86af8` 保留 AOSP cpustatsd，拒绝旧厂商入口。锁定 pahole 1.22，打开 vmlinux BTF，去掉未启用的 DSI 延迟探针。真机 PID 1392 稳定 60 秒，CPU 0–7 的生产和消费位置全部递增。原始证据在 `POWER/m1-btf-01/native122-live/`。仍有 fuseMedia 和 dmabufStats 两项待查，分别核 FUSE_BPF 与 KPROBES，严禁放松模块版本检查。

**下一步**　单独验证 `896f641cc` 的 VSOCKETS 内建配置。此前内存加载试验已证实能解决 traced errno 97，当前新启动尚未固化。验 CPU stats、Perfetto 实际数据源、同一 PID 稳定、无人工加载和核心功能回归。
'''+s[j:]
s=s.replace('27%、3810 mV','28%、3806 mV').replace('retry=6 / 3770 mV','retry=6 / 3788 mV')
s=s.replace('|已验 boot_a，UFS 修复|','|当前 boot_a，原生 BTF|'+chr(96)+'POWER/m1-btf-01/boot-native122.img'+chr(96)+' · 64,122,880|'+chr(96)+h+chr(96)+'|\n|上一个 boot_a，UFS 修复|').replace('|上一个 boot_a，GPT 修复|','|历史 boot_a，GPT 修复|')
t=s.index('若仅回退本次 UFS')
s=s[:t]+'若仅回退 native122，确认门禁后用 `fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261212-POWER-01/boot-control/boot-a17-early-ufs.img`。'+s[s.index('禁止自动回滚',t):]
assert s.count('|当前 boot_a')==1 and s.count(h)==1
tmp=p.with_suffix('.tmp')
with tmp.open('x',encoding='utf8',newline='\n') as f:f.write(s)
tmp.replace(p)
with (d/'native122-accepted.json').open('x') as f: json.dump(dict(sha256=h,bytes=b.stat().st_size,boot=bid),f)
print(len(s),bid)
