from pathlib import Path
import subprocess as sp,sys,shlex,re
dev=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell']
def cmd(s):
 return sp.check_output(dev+[s],timeout=32).decode(errors='replace').replace('\r','')
def root(s):return cmd('su 0 sh -c '+shlex.quote('set -eu\n'+s))
def focus():
 v=cmd('uiautomator dump /proc/self/fd/1 | cat')
 if 'com.android.launcher3' not in v:raise RuntimeError('No launcher')
assert 'deviceLocked=0' in cmd('dumpsys trust')
names={'vma':'msm_vma_job_run','unmap':'msm_iommu_pagetable_unmap','map':'msm_iommu_pagetable_map','free':'msm_gem_free_object','pages':'drm_gem_put_pages'}
reg="""cd /sys/kernel/tracing
group=tbgem
test ! -e events/$group
mkdir instances/$group
cd instances/$group
echo 0 > tracing_on
echo boot > trace_clock
echo 1536 > buffer_size_kb
"""
def end():
 root("""cd /sys/kernel/tracing
echo 0 > instances/tbgem/tracing_on
echo 0 > instances/tbgem/events/enable
rmdir instances/tbgem
if [ -d events/tbgem ]; then
 for e in events/tbgem/*/enable; do key=${e%/enable}; echo "-:${key#events/}" >> kprobe_events; done
fi
test ! -e events/tbgem""")
for short,func in names.items():
 for typ in ['p','r']:
  reg+='echo "'+typ+':$group/'+short+'_'+typ+' '+func+'" >> /sys/kernel/tracing/kprobe_events\n'
reg+='echo 1 > events/tbgem/enable\necho 1 > events/gpu_scheduler/enable\necho 1 > events/drm_msm_gpu/msm_gpu_submit/enable\necho 1 > events/drm_msm_gpu/msm_gpu_submit_flush/enable'
cmd('input keyevent KEYCODE_HOME')
focus()
cmd('input keyevent KEYCODE_APP_SWITCH')
focus()
root('cd /sys/kernel/tracing; test ! -e instances/tbgem; test ! -e events/tbgem')
try:
 root(reg)
 print('ready',flush=True)
 for i in range(3):
  cmd('input keyevent KEYCODE_HOME')
  focus()
  root('cd /sys/kernel/tracing/instances/tbgem; echo > trace; echo 1 > tracing_on')
  cmd('input keyevent KEYCODE_APP_SWITCH')
  focus()
  raw=root('cd /sys/kernel/tracing/instances/tbgem; echo 0 > tracing_on; cat trace')
  with Path(sys.argv[1]+str(i)+'.txt').open('x') as f:
   for line in raw.splitlines():
    if 'entries-in-buffer' in line:print(line,flush=True)
    if 'entries-in-buffer' in line or re.search(r': (?:[a-z]+_[pr]|drm_sched_job_\w+|msm_gpu_submit\w*): ',line):
     print(re.sub(r'\(.*?0x[0-9a-fA-F]+.*?\)','',line),file=f)
finally:
 end()
 cmd('input keyevent KEYCODE_HOME')
 print('removed',flush=True)
