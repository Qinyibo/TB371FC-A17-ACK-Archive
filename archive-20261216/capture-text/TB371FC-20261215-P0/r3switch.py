from p0device import *
backend=sys.argv[1]
check(backend in ('vk','gl'),'backend')
value='skiavkthreaded' if backend=='vk' else ''
old=sh('pidof surfaceflinger')
check(not sh('getprop debug.renderengine.backend'),'base property')
try:
 root('setprop debug.renderengine.backend '+shlex.quote(value)+'; setprop ctl.restart surfaceflinger')
 end=time.monotonic()+28
 while time.monotonic()<end:
  pid=sh('getprop init.svc_debug_pid.surfaceflinger')
  if pid and pid!=old and 'found' in sh('service check SurfaceFlinger').replace('not found','missing'):
   sf=sh('dumpsys SurfaceFlinger')
   api=[s.strip() for s in sf.splitlines() if re.search('GLES:|Vulkan:|Vulkan device|SkiaVk|RenderEngine supports|Vulkan API|activeMode=',s,re.I)]
   if 'activeMode=' in sf:
    print(old,pid,api[:7])
    log('r3switch.jsonl',[backend,old,pid,api,sh('getprop vendor.minigbm.debug')])
    break
 else:raise RuntimeError('not ready')
finally:
 root("setprop debug.renderengine.backend ''")
