from pathlib import Path
import time
p=Path('TB371FC-A17-LONG-RUN-V3.1-LIVE.md')
s=p.read_text(encoding='utf8')
idx=s.index('## 1. 唯一续跑记录')
last=s.index('- 本机工作树',idx)
s=s[:idx]+'''## 1. 唯一续跑记录 · 北京时间 '''+time.strftime('%F %T')+'''

**M2 进行中**。40915296f 迁移物理 vendor，b553ae336 改为原生 init，无叠挂。两轮早挂载 5 / 2 ms，第二轮 boot_completed 动作 14.206 秒。UFS 97 个节点仅固件 sde4/5/9 为只读。10885bdb3 加入 PM8150 RTC，time_daemon 退出循环消失，238 秒同 PID。裸计数日期在 1970，Android 需联网对时。当前仍 permissive。镜像来源仍含锁定的二进制输入，不宣称全源码冷构建。证据在 POWER/m2-baseline-01/。

保留 24c87f97c 的原生 cpustatsd / BTF、ed78d5740 的 VSOCKETS、10affaeca 静态 PM8150B。ADC5 usb_in_v_16_input 直接为 µV。检查每轮泵 enable=N、online=0，不主动升压。PD/PPS 外设未验。

**实机阻塞**。VintfObject.verifyBuildAtBoot 拒绝 vendor SEPolicy 30.0，A17 框架允许范围从 31.0 起。vendor_sepolicy.cil 4210 行引用 _30_0，不能改版本号或伪造映射。FCM target-level=5 与 SEPolicy 版本分开处理。7 个 restarting 仍待收口。A17 vndservicemanager 已单目标编过，尚未核实际命名空间，禁止覆盖全局 libbinder。

'''+s[last:]
s=s.replace('retry=6 / 3796 mV','retry=6 / 3788 mV').replace('29%、3817 mV','30%、3782 mV（TWRP）')
s=s.replace('|当前 boot_a，静态 PM8150B|','|当前 boot_a，RTC01|`POWER/m2-baseline-01/services/boot-rtc01.img` · 40,935,424|`1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5`|\n|上一个 boot_a，M2B02|`POWER/m2-baseline-01/boot-m2b02.img` · 40,935,424|`e438ab5dc15cfca0673972ca1eab6937b01b5b6629df6c6dddd981d317bc2fc8`|\n|历史 boot_a，静态 PM8150B|').replace('|上一个 boot_a，原生 Perfetto|','|历史 boot_a，原生 Perfetto|')
s=s.replace('|当前 vendor_a，Thermal01|','|当前 vendor_a，SVC01|`POWER/m2-baseline-01/services/vendor-svc01.img` · 556,978,176|`4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f`|\n|上一个 vendor_a，M2V01|`POWER/m2-baseline-01/vendor-m2v01.img` · 556,978,176|`5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d`|\n|历史 vendor_a，Thermal01|').replace('|上一个 vendor_a，USB01','|历史 vendor_a，USB01')
s=s[:s.index('当前 Thermal01 →')]+'''当前组合 RTC01 + SVC01。上一配对 RTC01 + M2V01。仅同机 TWRP 复核后由 POWER 执行 `python -B m2-svc01.py rollback`，若再单独回退 RTC01，复核门禁后在 Bootloader 用 `fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261212-POWER-01/m2-baseline-01/boot-m2b02.img`。'''+s[s.index('禁止自动回滚或跨级套脚本。'):]
s=s.replace('**实机阻塞**','''**当前**。ea40f36e7 去掉未就绪的 android.hardware.fingerprint 功能声明，保留驱动和 HAL。boot_id 369afc90-ddf6-4c34-8ebb-c9e791e9ff26，无叠挂早挂载 2 ms，boot_completed 动作 13.539 秒，A 成功。标准指纹接口 9 秒约 2 万次空转降至 125 秒零次。指纹不可用，预留到 M4 根据 QSEE 等前置验收后再恢复声明。

**实机阻塞**''')
assert s.count('|当前 boot_a')==s.count('|当前 vendor_a')==1
assert s.count('1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5')==s.count('4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f')==1
t=p.with_suffix('.next')
with t.open('x',encoding='utf-8',newline='\n') as f:f.write(s)
t.replace(p)
print(len(s))