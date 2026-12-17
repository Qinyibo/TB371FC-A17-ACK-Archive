from p0device import *
def allowed(domain,obj,cl,perms):
 cmd='p=/sys/fs/selinux/class/'+cl+'; exec 3<> /sys/fs/selinux/access; echo u:r:'+domain+':s0 u:object_r:'+obj+':s0 $(cat $p/index) ffffffff >&3;cat <&3;echo;for i in '+' '.join(perms.split())+'; do echo "$i $(cat $p/perms/$i)";done'
 lines=root(cmd).splitlines()
 bits=int(lines[0].split()[0],16)
 data={l.split()[0]:bool(bits&(1<<(int(l.split()[1])-1))) for l in lines[1:]}
 print(domain,obj,cl,hex(bits),data);log('r3policy.jsonl',[domain,obj,cl,lines,data])
for d in ('hal_power_default','vendor_init','init'):
 allowed(d,'cgroup','file','open write read getattr setattr')
 allowed(d,'cgroup','dir','search write add_name create')
allowed('vendor_init','init_svc_debug_prop','file','read open getattr map')
allowed('surfaceflinger','debug_prop','file','read open getattr map')
allowed('vendor_init','debug_prop','property_service','set')
