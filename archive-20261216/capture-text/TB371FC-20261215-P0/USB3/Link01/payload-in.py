import sys,re,json,statistics
from pathlib import Path
for name in sys.argv[1:]:
 p=Path(name)
 summary=json.loads((p/'summary.json').read_text())
 assert summary['ftrace'][0]==summary['ftrace'][1]
 log=[json.loads(s) for s in (p/'events.jsonl').read_text().splitlines()]
 events={f[0]:f[3] for f in log if f[0]!='sample'}
 n,sha=events['input']
 assert events['verified']==n and events['both-sha']==sha
 assert not any('cancel' in s or 'no-progress' in s for s in events)
 assert events['before'][2:5]==events['after'][2:5]
 assert events['before'][19:21]==events['after'][19:21]==events['session'][1]
 results={'payload':n,'sha256':sha,'screen':events['before'][4],'seconds':events['read-finish'][1]}
 # Recompute sampling intervals from the raw records. Older runs stored
 # only the duration from the final sample to process completion.
 windows=[(t,v[1]) for key,t,wall,v in log if key=='sample']
 times=[next(t for key,t,wall,v in log if key=='read-start'),*[t for t,_ in windows],
        next(t for key,t,wall,v in log if key=='read-finish')]
 results['max_sampling_interval_s']=round(max(y-x for x,y in zip(times,times[1:])),5)
 results['nonincreasing_samples']=sum(y[1]<=x[1] for x,y in zip(windows,windows[1:]))
 for d in ['in','out']:
  x=summary[d]
  assert not x['bad_status'] and not x['errors']
  assert x['bytes_submit_complete_device'][1]==x['bytes_submit_complete_device'][2]
  results[d+'_wire_bytes']=x['bytes_submit_complete_device'][1]
 s=(p/'trace.txt').read_text()
 pts=[(int(t)*1000000+int(u),int(n)) for t,u,n in re.findall(r'(\d+)\.(\d+): dwc3_gadget_giveback: ep1in: req \w+ length (\d+)/\d+ \w+ ==> 0',s)]
 assert sum(length for t,length in pts)==results['in_wire_bytes']
 i=next(i for i,x in enumerate(pts) if x[1]>512)
 j=max(i for i,x in enumerate(pts) if x[1]>512)
 assert sum(x[1] for x in pts[i:j+1])>=n
 gaps=sorted(y[0]-x[0] for x,y in zip(pts[i:j],pts[i+1:j+1]))
 assert gaps[0]>=0
 results.update(active_ms=(pts[j][0]-pts[i][0])/1e3,p50_us=statistics.median(gaps),p99_us=gaps[int(.99*len(gaps))],max_us=gaps[-1],speed_MB_s=n/1e6/results['seconds'])
 (p/'payload.json').write_text(json.dumps(results,indent=2)+'\n')
 print(name,results)
