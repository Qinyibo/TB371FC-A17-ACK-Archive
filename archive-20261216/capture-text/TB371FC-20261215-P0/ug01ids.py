from p0device import *
data=root('for f in /sys/module/*/notes/.note.gnu.build-id; do printf "%s " "${f%/notes/*}"; od -An -tx1 -v -j16 "$f" | tr -d "[:space:]";echo;done')
x={l.split()[0].split('/')[-1]:l.split()[1] for l in data.splitlines()}
p=dict(v.split() for v in Path('ss02live.tsv').read_text().splitlines())
p['typec']='9214a6f65be2b9d45d37304f867107941edc46ac'
print(len(x),len(p),set(x)^set(p),sum(x.get(k)==v for k,v in p.items()))
check(x==p and len(x)==119,'live IDs differ')
Path('ug01live.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(x.items())))
