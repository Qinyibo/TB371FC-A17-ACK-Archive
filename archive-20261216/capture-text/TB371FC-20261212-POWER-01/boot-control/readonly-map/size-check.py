"""Only fastboot getvar all. Compare names and byte counts, not GPT attributes."""
from pathlib import Path
from subprocess import run
import re,csv,datetime
root=Path(__file__).resolve().parent
v=run(['D:/TB371FC/platform-tools/fastboot.exe','-s','TB371FC-UNIT-A','getvar','all'],capture_output=True,text=True,timeout=15,check=True)
s=v.stdout+v.stderr
orig=Path('D:/capture/state-forensics-209/getvar-all-now.txt').read_text(encoding='utf8')
def index(t):
    assert all(a in t for a in ['serialno:TB371FC-UNIT-A','product:spinel','current-slot:a'])
    return {n:int(b,16) for n,b in re.findall(r'partition-size:([^:\s]+):\s*(0x[0-9A-Fa-f]+)',t)}
before,now=map(index,(orig,s))
pairs=list(csv.DictReader((root/'targets.tsv').open(),delimiter='\t'))
print(datetime.datetime.now().isoformat(),len(before),len(now))
print('all partition sizes changed:',[k for k in sorted(set(before)|set(now)) if before.get(k)!=now.get(k)])
same=0
with (root/'size-check.tsv').open('x',newline='') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['base','old_A','old_B','now_A','now_B'])
    for row in pairs:
        base=row['base']
        a,b=base+'_a',base+'_b'
        w.writerow([base,before.get(a),before.get(b),now.get(a),now.get(b)])
        if row['predicted_A_parent']!='-' and a in now and b in now and now[a]==before.get(a) and now[b]==before.get(b):
            same+=1
        elif a in now or b in now or row['predicted_A_parent']!='-': print('review',base,now.get(a),now.get(b))
print('stable pairs:',same)
print([l for l in s.splitlines() if re.search('slot-successful:a:|slot-retry-count:a:|battery-voltage:',l)])
