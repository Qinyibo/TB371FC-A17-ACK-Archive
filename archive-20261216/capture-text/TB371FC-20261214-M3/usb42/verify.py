"""Verify clean Kbuild imports and map the old six PHY writes without programming them."""
from pathlib import Path
import re,os,hashlib,subprocess as sp
def require(ok,msg):
    if not ok: raise ValueError(msg)
def cmd(*args):return sp.check_output(args,text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
job,k,ko,u,stage=map(lambda key:Path(os.environ[key]),('job','k','ko','u26','t42'))
old=u/'ss/hw/clean/boot/ps5169.ko'
new=stage/'c/clean/ps5169.ko'
repeat=stage/'c/repro/fresh/ps5169.ko'
require(new.read_bytes()==repeat.read_bytes(),'cross-build mismatch')
require((ko/'Module.symvers').read_bytes()==(job/'repro/fresh/out/Module.symvers').read_bytes(),'different inputs')
def versions(p):
    return {name:crc for crc,name in (line.split() for line in cmd('modprobe','--show-modversions',p).splitlines())}
imports=versions(new)
base=versions(old)
symbols={cols[1]:(cols[0],cols[2]) for cols in (s.split() for s in (ko/'Module.symvers').read_text().splitlines())}
require(set(base)-set(imports)=={'devm_regulator_get','regulator_disable','regulator_enable'},'old regulator references')
require(set(imports)-set(base)=={'devm_regulator_get_enable_optional'},'unexpected imports')
require({'regmap_raw_read','device_property_present'} <= set(imports),'lost chip read or firmware query')
order=(u/'ss/hw/boot.load').read_text().splitlines()
def verify(needed,providers,sequence):
    for symbol,value in needed.items():
        require(symbol in providers and providers[symbol][0]==value,'bad CRC '+symbol)
        provider=providers[symbol][1]
        if provider=='vmlinux':continue
        module=Path(provider).name+'.ko'
        require(module in sequence and sequence.index(module)<sequence.index('ps5169.ko'),'order '+module)
        require((old.parent/module).is_file(),module)
verify(imports,symbols,order)
for item in ('vermagic','depends','alias'):
    a=cmd('modinfo','-F',item,new)
    require(a and a==cmd('modinfo','-F',item,old),item)
    print(item,a)
print('old',old.stat().st_size,sha(old))
print('new',new.stat().st_size,sha(new))
print('imports',len(base),'->',len(imports),'matched, provider order valid')
key='devm_regulator_get_enable_optional'
for label,table,seq in [('missing regulator',{s:v for s,v in symbols.items() if s!=key},order),('stale crc',dict(symbols,**{key:('0xdeadbeef','vmlinux')}),order),('typec late',symbols,[s for s in order if s!='typec.ko']+['typec.ko']),('missing bridge',symbols,[s for s in order if s!='aux-bridge.ko'])]:
    try:verify(imports,table,seq)
    except ValueError as e:print('REJECT',label,e)
    else:raise ValueError(label)
legacy=Path(os.environ['legacy42'])/'qmp-and-kbuild-ps5169.patch'
print('legacy QMP source',sha(legacy))
qcom=k/'drivers/phy/qualcomm'
c=(qcom/'phy-qcom-qmp-combo.c').read_text()
h=(qcom/'phy-qcom-qmp-qserdes-txrx-v4.h').read_text()
def body(name):return c.split(name+' = {',1)[1].split('};',1)[0]
config=body('sm8250_usb3dpphy_cfg')
require('&qmp_combo_offsets_v3' in config and 'sm8250_usb3_tx_tbl' in config,'wrong SoC')
registers={int(addr,16):name for name,addr in re.findall(r'#define\s+(QSERDES_V4_TX_\w+)\s+(0x[0-9a-fA-F]+)',h)}
tx=body('sm8250_usb3_tx_tbl[]')
regs=body('qmp_combo_offsets_v3')
writes=re.findall(r'writel_relaxed\((0x[0-9a-f]+), phy->base \+ (0x[0-9a-f]+)\)',legacy.read_text())
require(len(writes)==6,'legacy write set')
for label,v in [('ss','ss/clean/board.dtb'),('dp','tree/clean/board.dtb')]:
    dt=u/v
    require(cmd('fdtget','-ts',dt,'/soc@0/phy@88e8000','compatible')=='qcom,sm8250-qmp-usb3-dp-phy',label)
    props=cmd('fdtget','-p',dt,'/soc@0/geniqup@ac0000/i2c@a84000/redriver@28').splitlines()
    require('vcc-supply' not in props and 'reset-gpios' not in props and 'orientation-switch' in props,label)
    print(label,'board',sha(dt))
for lane in ['txa','txb']:
    offset=int(re.search(r'\.'+lane+r'\s*=\s*(0x[0-9a-f]+)',regs)[1],16)
    found={}
    for val,addr in writes:
        diff=int(addr,16)-offset
        if not 0<=diff<0x200:continue
        name=registers[diff]
        require(name not in tx and name not in found,'already configured')
        print(lane,addr,name,val,'not in SM8250 USB TX table')
        found[name]=int(val,16)
    require(found=={'QSERDES_V4_TX_TX_DRV_LVL':48,'QSERDES_V4_TX_PRE_EMPH':0,'QSERDES_V4_TX_TX_EMP_POST1_LVL':0},lane)
