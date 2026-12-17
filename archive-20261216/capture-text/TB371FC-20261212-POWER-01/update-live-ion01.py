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
f=Path("m3-memory/boot-ion01.img")
assert f.stat().st_size==40935424 and hashlib.sha256(f.read_bytes()).hexdigest()=="f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493"
part("**当前 RTC01 + SVC03**","用户 0 解锁","**当前 ION01 + SVC03**　9fa52ebf-faf9-472b-b78b-022f871b4443，")
part("TWRP 重启到 ADB","ea40f36e7","Bootloader 重启到 ADB 23.672 秒，内核 13.485 秒结束启动动画，早挂载 4 ms。664414567 已从同树重编 QSEECom，修复 first stage 旧模块，实机通用 ION 返回 ENODEV、DMA 堆分配 4096 成功。/dev/ion 仍是 device 标签，未验 enforcing。8b224300f 与 06d76199a 验双 ABI memfd 和 8 GiB 内存布局。POWER/m3-memory/memory01 编译后 module_layout 改变，不得单刷或混用旧模块。")
s=s.replace("|当前 boot_a，RTC01|","|当前 boot_a，ION01|POWER/m3-memory/boot-ion01.img · 40,935,424|f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493|\n|上一个 boot_a，RTC01|").replace("|上一个 boot_a，M2B02|","|历史 boot_a，M2B02|")
part("当前组合 RTC01","M2B02 只与","当前组合 ION01 + SVC03。上一组 RTC01 + SVC03。核电量、身份、槽位及哈希后，在 POWER 执行 fastboot -s TB371FC-UNIT-A flash boot_a m2-baseline-01/services/boot-rtc01.img。")
with Path("m3-memory/previous-live.md").open("x",encoding="utf8") as old: old.write(p.read_text(encoding="utf8"))
p.write_text(s,encoding='utf8')
print(s.splitlines()[4],s.splitlines()[10][:75])
