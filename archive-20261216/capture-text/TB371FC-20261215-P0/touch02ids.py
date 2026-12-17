from p0device import *
data=root('for f in /sys/module/*/notes/.note.gnu.build-id; do printf "%s " "${f%/notes/*}"; od -An -tx1 -v -j16 "$f" | tr -d "[:space:]";echo;done')
x={l.split()[0].split('/')[-1]:l.split()[1] for l in data.splitlines()}
p=dict(v.split() for v in Path('rpc01live.tsv').read_text().splitlines())
p["nt36523_ts"]="f9fb1599749fc5d9a08fad74876c12ca24db701c"
print(len(x),len(p),set(x)^set(p),sum(x.get(k)==v for k,v in p.items()))
check(x==p and len(x)==115,'live IDs differ')
Path('touch02live.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(x.items())))
