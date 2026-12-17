from p0device import *
data=root('for f in /sys/module/*/notes/.note.gnu.build-id; do printf "%s " "${f%/notes/*}"; od -An -tx1 -v -j16 "$f" | tr -d "[:space:]";echo;done')
x={l.split()[0].split('/')[-1]:l.split()[1] for l in data.splitlines()}
p=dict(v.split() for v in Path('touch02live.tsv').read_text().splitlines())
p["sdhci_msm"]="6805d9f0e4d32a017999faf884b78f3a6b8b0284"
print(len(x),len(p),set(x)^set(p),sum(x.get(k)==v for k,v in p.items()))
check(x==p and len(x)==116,'live IDs differ')
Path('sd02live.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(x.items())))
