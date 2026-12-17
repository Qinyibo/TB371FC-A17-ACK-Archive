from pathlib import Path as P
from hashlib import sha256
import os,subprocess as sp,csv
def cmd(*args):return sp.check_output(args,text=True).strip()
def require(condition,reason):
    if not condition:raise ValueError(reason)
job=P(os.environ['job'])
boot=job/'release/modules/boot'
modules={r['filename']:r for r in csv.DictReader((job/'release/gate/modules.tsv').open(),delimiter='\t') if r['origin']=='boot'}
allsyms={}
for f in ['clean/out/Module.symvers','clean/oot/Module.symvers']:
    for line in (job/f).read_text().splitlines():
        crc,fn,*_=line.split()
        allsyms[fn]=crc
def verify_order(order):
    require(len(set(order))==len(order)==100 and set(order)==modules.keys(),'inventory')
    seen=set()
    for name in order:
        row=modules[name]
        deps={x.replace('-','_') for x in row['depends'].split(',') if x}
        require(not deps-seen,(name,deps-seen))
        seen.add(row['name'])
    require(order.index('tb371fc_charge_report.ko')<order.index('mm8013.ko'),'USB supplier after gauge')
verify_order(P('boot.load').read_text().splitlines())
try:verify_order((P(os.environ['up'])/'boot.load').read_text().splitlines())
except ValueError as e:
    if str(e)!='USB supplier after gauge':raise
    print('Previous order rejected by supplier check')
else:raise ValueError('Bad order accepted')
for kind in ['clean/mm8013.ko','clean-oot/tb371fc_charge_report.ko']:
    f=P(kind)
    other=P('repro')/kind.replace('clean','fresh')
    require(f.read_bytes()==other.read_bytes(),'not reproducible')
    for key in ['vermagic','depends','alias']:
        require(cmd('modinfo','-F',key,f)==cmd('modinfo','-F',key,boot/f.name),key)
    def symbols(ko):return {n:crc for crc,n in [row.split() for row in cmd('modprobe','--show-modversions',ko).splitlines()]}
    values=symbols(f)
    require(all(allsyms.get(x)==v for x,v in values.items()),'CRC')
    old=symbols(boot/f.name)
    expected={'mm8013.ko':{'power_supply_get_property_from_supplier'},
              'tb371fc_charge_report.ko':{'system_freezable_wq','_dev_err','___ratelimit','memcpy'}}
    require(set(values)-set(old)==expected[f.name],'Review new imports: '+str(set(values)-set(old)))
    print(kind,f.stat().st_size,sha256(f.read_bytes()).hexdigest(),'imports',len(values),'CRC OK')
    print('added imports',sorted(set(values)-set(old)),'removed',sorted(set(old)-set(values)))
require('power_supply_get_property_from_supplier' in symbols(P('clean/mm8013.ko')),'not using supplier')
require('power_supply_get_by_name' not in values,'reverse lookup')
print('100 boot modules, including the linked supplier/gauge. Two distinct source directories agree.')
