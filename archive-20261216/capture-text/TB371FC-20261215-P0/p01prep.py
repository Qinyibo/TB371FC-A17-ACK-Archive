from pathlib import Path
from p0device import *
ids=dict()
for pkg,old,children in [('surfaceflinger',15810,{'RenderEngine':15823}),('com.android.launcher3',16363,{'RenderThread':16438,'TASKBAR_UI_THRE':16415}),('com.android.systemui',16195,{})]:
 pid=sh('pidof '+pkg);check(pid.isdigit(),pid)
 ids[str(old)]=pid
 for t,n in children.items():
  s=root('grep -l -x '+t+' /proc/'+pid+'/task/*/comm')
  check(len(s.splitlines())==1,s)
  ids[str(n)]=s.split('/')[-2]
print(ids);Path('p01ids.json').write_text(json.dumps(ids))
for orig,out in [('p0device.py','p01device.py'),('p0hot.py','p01hot.py'),('r3draw.py','p01draw.py'),('r3lat.sql','p01lat.sql'),('r3lat.py','p01lat.py'),('p0chain.sql','p01chain.sql'),('r3stat.py','p01stat.py')]:
 s=Path(orig).read_text()
 for k,v in ids.items():s=re.sub(r'(?<!\d)'+k+r'(?!\d)',v,s)
 s=s.replace('from p0device','from p01device')
 if orig in ('p0hot.py','r3draw.py'):
  s=s.replace("check(variant in ['u','b','ub','a'],'variant')","check(variant=='a','native only')").replace("('8500000' if variant=='u' else '5944444')","'8500000'")
  s=s[:s.index(" vote=")]+s[s.index(" script+='echo ready;"):]
  s=s.replace("script+='echo ready;","script='set -eo pipefail; echo ready;") if "script+=" in s else s.replace("script='echo ready;","script='set -eo pipefail; echo ready;")
  s=s.replace('t) service call android.hardware.power.IPower/default 3 i32 0 i32 150 ;; ','')
  s=s[:s.index("     send('t'")]+"""     send('s')
"""+s[s.index('     sample='):]
  s=s.replace("   check(sh('cat '+ctl)=='0.00','restore clamp')","   print('after',sh('cat '+ctl),flush=True)")
 if orig=='r3lat.py':s=s.replace("['rap','rbp','r3base','r3b']","sys.argv[1:]");s='import sys\n'+s
 if orig=='r3stat.py':s=s.replace("['r3base','r3b','r3c','r3cv']","sys.argv[1:]").replace('r3result.csv','p01result.csv');s='import sys\n'+s
 Path(out).write_text(s)
