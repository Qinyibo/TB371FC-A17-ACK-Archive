from r2threads import *
check('Asleep' in sh('dumpsys power'),'not idle')
check(sh('pidof surfaceflinger')=='19617','pid')
check(root('service call SurfaceFlinger 1047 i64 5944444 i64 5944444 i64 12888888')=='Result: Parcel(NULL)','1047')
root("setprop debug.sf.use_phase_offsets_as_durations ''; echo 0-7 > /dev/cpuset/system-background/cpus; echo 0-7 > /dev/cpuset/restricted/cpus")
orig={r['tid']:r['cpuset'] for r in csv.DictReader(open('r3vkorig.threads'))}
cur=save('r3vkend')
for t in cur:
 if t['tid'] not in orig:
  check(t['pid']=='19617' and t['name'] in ['HWC release','GPU completion'],'new thread '+str(t))
  orig[t['tid']]='/system-background'
root('; '.join('echo '+t['tid']+' > /dev/cpuset'+orig[t['tid']]+'/tasks' for t in cur)+';rmdir /dev/cpuset/display')
after=scan()
check(all(t['affinity']=='0-7' and t['cpuset']==orig[t['tid']] for t in after),'restore')
print(len(after),'restored')
