from p0device import *
data=root('for f in /sys/module/*/notes/.note.gnu.build-id; do printf "%s " "${f%/notes/*}"; od -An -tx1 -v -j16 "$f" | tr -d "[:space:]";echo;done')
x={l.split()[0].split('/')[-1]:l.split()[1] for l in data.splitlines()}
p=dict(v.split() for v in Path('soc01live.tsv').read_text().splitlines())
p["fastrpc"]="3b7ec06b2e6c5ba809244b835ed940c464f91bff"
print(len(x),len(p),set(x)^set(p),sum(x.get(k)==v for k,v in p.items()))
check(x==p and len(x)==115,'live IDs differ')
Path('rpc01live.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(x.items())))
