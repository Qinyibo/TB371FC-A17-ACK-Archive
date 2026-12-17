from pathlib import Path
import subprocess as sp,shlex,re,json,sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell']
def sh(cmd):
 return sp.check_output(adb+[cmd],timeout=26).decode('utf8','replace').replace('\r','').strip()
def root(cmd):
 return sh('su 0 sh -c '+shlex.quote('set -eu; '+cmd))
folder='/sys/kernel/tracing/instances/tb37_perf'
def state():
 x=sh("dumpsys SurfaceFlinger")
 return [int(re.search(key+r': (\d+)',x)[1]) for key in ('Total frames count','Failed to test commit frames','Failed to commit frames','GPU missed frame count')]+list(map(int,re.search(r'TOTAL: (\d+) / GPU: (\d+)',x).groups()))
def phase(tag,cmd):
 ids={app:sh('pidof '+app) for app in ['surfaceflinger','com.android.launcher3','com.android.systemui','com.android.settings']}
 print(tag,ids)
 a=state()
 root("cd "+folder+"; echo 0 > tracing_on; echo > trace; echo 1 > tracing_on")
 try:
  result=sh('cat /proc/uptime && '+cmd+' && cat /proc/uptime')
 finally:
  root('echo 0 > '+folder+'/tracing_on')
 z=state()
 record=dict(apps=ids,events=[],deltas=[b-x for b,x in zip(z,a)],uptimes=[float(x.split()[0]) for x in result.splitlines() if re.fullmatch(r'[\d.]+ [\d.]+',x)])
 lines=root('cd '+folder+'; cat trace').splitlines()
 headers=[l for l in lines if 'entries-in-buffer' in l]
 print(headers[:1],record['deltas'],flush=True)
 for line in lines:
  evt=re.search(r'(\d+\.\d+): (msm_gpu_submit_retired|msm_gpu_freq_change|qcom_bwmon_update|icc_set_bw|devfreq_frequency): (.*)$',line)
  if evt:record['events'].append(evt.groups())
 record['headers']=headers
 if not record['events']:raise RuntimeError('missing trace')
 with Path(sys.argv[1]+'-'+tag+'.json').open('x') as fp:json.dump(record,fp)
def focus(pkg):
 xml=sh('uiautomator dump /proc/self/fd/1 | cat')
 if pkg not in xml:raise RuntimeError('Unexpected focus')
h='input keyevent KEYCODE_HOME'
s='am start -W -a android.settings.SETTINGS'
sw='input swipe 920 2930 920 1160 240'
assert 'deviceLocked=0' in sh('dumpsys trust')
assert 'cur=1840x2944' in sh('dumpsys window displays')
sh(s)
focus('com.android.settings')
sh(sw)
focus('com.android.launcher3')
events=['drm_msm_gpu/msm_gpu_submit_retired','drm_msm_gpu/msm_gpu_freq_change','icc_bwmon/qcom_bwmon_update','interconnect/icc_set_bw','devfreq/devfreq_frequency']
root('mkdir '+folder)
try:
 root('cd '+folder+'; echo 0 > tracing_on; echo boot > trace_clock; echo 2048 > buffer_size_kb; '+'; '.join('echo 1 > events/'+e+'/enable' for e in events))
 phase('page',' && '.join(['input swipe 1500 1450 270 1450 310','input swipe 270 1450 1500 1450 310']*3))
 for j in range(3):
  sh(s)
  focus('com.android.settings')
  phase('return'+str(j),sw+' && uiautomator dump /proc/self/fd/1 | wc -c')
  focus('com.android.launcher3')
 phase('recents','input keyevent KEYCODE_APP_SWITCH && uiautomator dump /proc/self/fd/1 | wc -c')
finally:
 root('cd '+folder+'; echo 0 > tracing_on; echo 0 > events/enable; cd ..; rmdir tb37_perf')
 sh(h)
