from pathlib import Path as P
import hashlib,os,re,subprocess
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*a):return subprocess.check_output(a,text=True).strip()
def check(ok,why):
    if not ok:raise ValueError(why)
def imports(p):return {s:c for c,s in [r.split() for r in cmd('modprobe','--show-modversions',p).splitlines()]}
t=P(os.environ['t47'])
f=P(os.environ['svc45'])
k=P(os.environ['ko'])
m='tb371fc_charge_report.ko'
new=t/'clean'/m
old=f/'clean-oot'/m
check(sha(new)==sha(t/'repro/fresh'/m),'different builds')
for key in ['vermagic','depends']:check(cmd('modinfo','-F',key,new)==cmd('modinfo','-F',key,old),key)
symbols={s[1]:s[0] for s in [line.split() for line in (k/'Module.symvers').read_text().splitlines()]}
imp=imports(new)
for sym,crc in imp.items():check(symbols.get(sym)==crc,sym)
check(set(imp)-set(imports(old))=={'spmi_find_device_by_of_node','of_find_compatible_node'},'unexpected import')
check(not any('write' in name or 'set_property' in name or 'spmi_device_alloc' in name for name in imp),'unexpected operation')
check('spmi_ext_register_readl' in imp,'missing reads')
print('module',sha(new),new.stat().st_size,'bytes, imports',len(imp),'CRC matched')
print('removed',sorted(set(imports(old))-set(imp)))
print('added',sorted(set(imp)-set(imports(old))))
for dt in [P(os.environ['live39']),P(os.environ['job'])/'release/boot/after/dtb']:
    names=cmd('fdtget','-l',dt,'/soc@0/spmi@c440000').splitlines()
    pm=[]
    for name in names:
        p='/soc@0/spmi@c440000/'+name
        if 'compatible' not in cmd('fdtget','-p',dt,p).splitlines():continue
        if 'qcom,pm8150b' in cmd('fdtget','-ts',dt,p,'compatible').split():pm.append(name)
    check(pm==['pmic@2'],pm)
    print(dt.name,pm,sha(dt))
