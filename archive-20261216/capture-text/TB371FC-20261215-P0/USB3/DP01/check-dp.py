import subprocess as sp,os,hashlib
from pathlib import Path
cn=os.environ['CN']
dp=os.environ['DP']
dr=os.environ['DR']
ps=os.environ['PS']
qmp=os.environ['QMP']
bus=os.environ['I19']
fsa=bus+'/typec-mux@42'
def prop(dt,node,key,kind='x'):
 return sp.check_output(['fdtget','-t',kind,dt,node,key],text=True).strip()
def num(dt,n,k): return int(prop(dt,n,k),16)
def ep(n,i):return n+'/ports/port@'+str(i)+'/endpoint'
def edge(dt,a,b):
 if num(dt,a,'remote-endpoint')!=num(dt,b,'phandle') or num(dt,b,'remote-endpoint')!=num(dt,a,'phandle'):
  raise ValueError('nonreciprocal link: '+a+' '+b)
def graph(dt,with_dp):
 assert prop(dt,bus,'status','s')=='okay' and prop(dt,bus.replace('i2c@','spi@'),'status','s')=='disabled'
 assert num(dt,bus,'clock-frequency')==400000 and num(dt,fsa,'reg')==0x42
 assert prop(dt,fsa,'compatible','s')=='fcs,fsa4480'
 for k in ['orientation-switch','mode-switch']: assert prop(dt,fsa,k)==''
 for k in ['data-role','power-role','op-sink-microwatt','sink-pdos']:
  assert prop(dt,cn,k)==prop('base.dtb',cn,k)
 for k in ['dr_mode','phys','phy-names']:assert prop(dt,dr,k)==prop('base.dtb',dr,k)
 for k in ['vdda-phy-supply','vdda-pll-supply','orientation-switch','mode-switch']:assert prop(dt,qmp,k)==prop('base.dtb',qmp,k)
 for k in ['parade,fine-tune-lfps-swing','orientation-switch','retimer-switch']:assert prop(dt,ps,k)==prop('base.dtb',ps,k)
 edge(dt,ep(cn,0),ep(dr,0))
 edge(dt,ep(cn,1),ep(ps,0))
 edge(dt,ep(cn,2),fsa+'/port/endpoint')
 edge(dt,ep(ps,1),ep(qmp,0))
 edge(dt,ep(qmp,1),ep(dr,1))
 if with_dp:
  assert prop(dt,dp,'status','s')=='okay'
  assert prop(dt,cn+'/altmodes/displayport','svid','bx')=='ff 1'
  assert num(dt,cn+'/altmodes/displayport','vdo')==0x1c46
  assert prop(dt,ep(dp,1),'data-lanes')=='0 1 2 3'
  edge(dt,ep(dp,1),ep(qmp,2))
  assert prop(dt,dp,'phys')==prop('base.dtb',dp,'phys')==prop(dt,qmp,'phandle')+' 1'
 else:
  assert prop(dt,dp,'status','s')=='disabled'
  assert 'altmodes' not in sp.check_output(['fdtget','-l',dt,cn],text=True).splitlines()
assert Path('base.dtb').read_bytes()==Path(os.environ['DT']).read_bytes()
for t in ['aux','dp']:
 graph(t+'.dtb',t=='dp')
 print(t,'preserves PD, power and data roles, SS03 PS5169, HS, SS and combo PHY, SBU reciprocal')
bad=Path('disconnected-test.dtb')
bad.write_bytes(Path('dp.dtb').read_bytes())
sp.run(['fdtput','-t','x',str(bad),ep(cn,2),'remote-endpoint',prop('dp.dtb',ep(ps,0),'phandle')],check=True)
try:graph(str(bad),True)
except ValueError as e:
 assert 'nonreciprocal link:' in str(e)
 print('negative:',e)
else:raise AssertionError('broken endpoint accepted')
graph('dp.dtb',True)
print('verified original remains valid')
