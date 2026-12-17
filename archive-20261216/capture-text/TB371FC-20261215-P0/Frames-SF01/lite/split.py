from pathlib import Path
import subprocess,os
parts={
'sf':"""select s.id,s.parent_id,s.ts,s.dur,t.tid,s.name,extract_arg(s.arg_set_id,'transaction id') txid,extract_arg(s.arg_set_id,'destination process') dest from slice s join thread_track tt on tt.id=s.track_id join thread t using(utid) where t.tid in (586,370) and (s.name glob 'composite [0-9]*' or s.name in ('binder transaction','binder reply','present','presentAndGetReleaseFences','presentFrameAndReleaseLayers for Primary display (0)','HwcPresentDisplay 0','PresentStagedComposition'))""",
'br':"""select ts,extract_arg(e.arg_set_id,'debug_id') txid from ftrace_event e join thread t using(utid) where e.name='binder_transaction_received' and t.tid=370""",
'cr':"""select ts,name,utid,extract_arg(arg_set_id,'context') ctx,extract_arg(arg_set_id,'seqno') seq from ftrace_event where name in ('dma_fence_init','dma_fence_signaled') and extract_arg(arg_set_id,'timeline')='CRTC:90-crtc-0' and extract_arg(arg_set_id,'driver')='msm'""",
'exp':"""select display_frame_token token,x.ts+x.dur target from expected_frame_timeline_slice x join process p using(upid) where p.pid=586 and x.dur>0""",
'vb':"""select ts,extract_arg(arg_set_id,'time') ns,extract_arg(arg_set_id,'seq') seq from ftrace_event where name='drm_vblank_event' order by ts"""}
for n,q in parts.items():
 p=subprocess.run([os.environ['TP'],'-Q',q,'../wr01lite.pftrace'],capture_output=True,timeout=8,text=True,check=True)
 Path(n+'.csv').write_text(p.stdout)
 print(n,len(p.stdout.splitlines())-1)
