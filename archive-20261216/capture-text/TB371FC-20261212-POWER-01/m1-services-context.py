from gate2 import run,root
import re,csv
d=root/'music02/thermal01-services'
boot=(d/'identity.txt').read_text().splitlines()[0]
assert run('shell','cat /proc/sys/kernel/random/boot_id')==boot
rows=list(csv.DictReader((d/'services.tsv').open(),delimiter='\t'))
logs=run('shell','logcat -d -b all -v monotonic -t 16000',timeout=35).splitlines()
assert run('shell','cat /proc/sys/kernel/random/boot_id')==boot
with (d/'failure-context.txt').open('x',encoding='utf8') as f:
 for row in rows:
    n=row['service']
    if row['linker']:continue
    events=[(i,m[1]) for i,v in enumerate(logs) if (m:=re.search("Service '"+re.escape(n)+"' \\(pid (\\d+)\\) exited",v))]
    print(n,len(events),file=f)
    if events:
        i,pid=events[-1]
        lines=[v for v in logs[max(0,i-250):i] if re.search(r"^\s*[\d.]+\s+"+pid+r"\s+",v)]
        for v in lines[-8:]:print(v[:250],file=f)
        print(n,'pid',pid,lines[-1][35:140] if lines else 'no log')
