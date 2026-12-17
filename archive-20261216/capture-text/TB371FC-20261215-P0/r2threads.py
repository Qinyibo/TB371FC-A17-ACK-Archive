from p0device import *
import csv
def scan():
 data=root('for p in $(pidof surfaceflinger) $(pidof android.hardware.composer.hwc3-service.drm); do for t in /proc/$p/task/*; do echo "@$p"; cat $t/stat $t/cgroup; grep -e Cpus_allowed_list $t/status; grep uclamp $t/sched; done; done')
 out=[]
 for row in data.split('@')[1:]:
  l=row.splitlines()
  stat=l[1]; v=stat[stat.rindex(')')+2:].split()
  out.append(dict(pid=l[0],tid=stat.split()[0],name=stat[stat.index('(')+1:stat.rindex(')')],cpu=v[36],rt=v[37],policy=v[38],nice=v[16],cpuset=l[2].split(':')[-1],cpu_group=l[3].split(':')[-1],affinity=l[6].split()[-1],uclamp_min=l[7].split()[-1],effective_min=l[9].split()[-1],effective_max=l[10].split()[-1]))
 check(len(set(x['pid'] for x in out))==2,'sf/hwc')
 return out
def save(n):
 data=scan()
 with open(n+'.threads','x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
 return data
if __name__=='__main__':save(sys.argv[1])
