import csv, subprocess, tempfile, sys
from pathlib import Path
base=Path(__file__).resolve().parent
board=Path(sys.argv[1])
def verify(kernel, source, error):
    run=subprocess.run([sys.executable,base/'verify-ssc.py',board,kernel,source],text=True,capture_output=True)
    if run.returncode!=1 or error not in run.stderr:
        raise ValueError((run.returncode,run.stderr,run.stdout))
    print("Rejected",run.stderr.strip())
with tempfile.TemporaryDirectory() as d:
    k, t=Path(d)/"kernel", Path(d)/"elf.tsv"
    k.write_text("CONFIG_ARM64_4K_PAGES=y\n")
    fields="path arch cls page16 min_align sha256".split()
    rows=[]
    for line in (base/"C208-ssc.sha256").read_text().splitlines():
        h,p=line.split("  ")
        rows.append([p,"EM_AARCH64",64,0,'0x1000',h])
    def save(data):
        with t.open('w',newline='') as f:
            w=csv.writer(f,delimiter='\t'); w.writerow(fields); w.writerows(data)
    save(rows+[['lib64/libEGL_mesa.so','EM_AARCH64',64,0,'0x1000','0'*64]])
    verify(k,t,'Unauthorized PT_LOAD exception')
    save(rows[1:])
    verify(k,t,'Missing SSC inputs')
    rows[0][-1]='0'*64
    save(rows)
    verify(k,t,'SSC ELF changed')
    k.write_text("CONFIG_ARM64_16K_PAGES=y\n")
    verify(k,t,'No SSC exemptions')
