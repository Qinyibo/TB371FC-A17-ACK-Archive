from p0device import *
props={'debug.sf.late.sf.duration':'8500000','debug.sf.late.app.duration':'12888888','debug.sf.use_phase_offsets_as_durations':'true'}
for period in ['early','earlyGl']:
 for who in ['sf','app']:props['debug.sf.'+period+'.'+who+'.duration']=props['debug.sf.late.'+who+'.duration']
check(all(not sh('getprop '+k) for k in props),'overrides')
check(sh('settings get system min_refresh_rate;settings get system peak_refresh_rate').split()==['144.0','144.0'],'initial')
def mode(hz):
 t=time.monotonic()
 while time.monotonic()-t<4:
  d=display()
  if 'vsyncRate='+str(hz)+'.00 Hz' in next(x for x in d if 'activeMode=' in x):
   return d
 raise RuntimeError(('mode failed',hz,d[:5]))
def record(hz,d,label):
 print(label,hz,d[:3],flush=True)
 log('r3explicit.jsonl',[hz,label,d[:6],snap()])
try:
 record(144,mode(144),'before')
 root(';'.join('setprop '+k+' '+v for k,v in props.items()))
 for hz in [120,60,144]:
  sh('settings put system min_refresh_rate 0.0; settings put system peak_refresh_rate '+str(hz)+'.0; cmd display set-user-preferred-display-mode 2944 1840 '+str(hz)+' 0 false')
  d=mode(hz)
  record(hz,d,'property')
  check(all('8500000 ns' in x and '12888888 ns' in x for x in d[:3]),'duration')
  sh('input swipe 1500 1450 270 1450 310 && input swipe 270 1450 1500 1450 310')
  record(hz,mode(hz),'active')
finally:
 try:
  root(';'.join('setprop '+k+" ''" for k in props))
  sh('cmd display reset-user-preferred-display-mode 0;settings put system peak_refresh_rate 144.0;settings put system min_refresh_rate 144.0')
  d=mode(144)
  record(144,d,'restore')
  check('5944444 ns' in str(d[:3]),'restore durations')
 finally:sh('input keyevent KEYCODE_SLEEP')
