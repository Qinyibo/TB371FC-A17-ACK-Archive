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
f=Path("m4-venus/boot-venus01.img")
assert f.stat().st_size==40935424 and hashlib.sha256(f.read_bytes()).hexdigest()=="a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240"
part("**当前 ION01 + SVC03**","664414567","**当前 Venus01 + SVC03**　ae0701a2-2163-4fd1-a5e0-780c88e900a1，用户 0 解锁、A 成功。Bootloader 重启到 ADB 24.109 秒，内核 13.725 秒结束启动动画，13.860 秒 boot_completed 动作，早挂载 4 ms。341ad8a01 合入 0017/18/20/21，24/24 次未附加缓冲区的 AVC/HEVC 会话正常关闭并进入 runtime suspend。只注册软件 C2，真正硬解未验，见 POWER/m4-venus。")
s=s.replace("|当前 boot_a，ION01|","|当前 boot_a，Venus01|POWER/m4-venus/boot-venus01.img · 40,935,424|a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240|\n|上一个 boot_a，ION01|").replace("|上一个 boot_a，RTC01|","|历史 boot_a，RTC01|")
part("当前组合 ION01","M2B02 只与","当前组合 Venus01 + SVC03。上一组 ION01 + SVC03。核电量、身份、槽位及哈希后，在 POWER 执行 fastboot -s TB371FC-UNIT-A flash boot_a m3-memory/boot-ion01.img。")
with Path("m4-venus/previous-live.md").open("x",encoding="utf8") as old: old.write(p.read_text(encoding="utf8"))
p.write_text(s,encoding='utf8')
print(s.splitlines()[4],s.splitlines()[10][:75]) 
