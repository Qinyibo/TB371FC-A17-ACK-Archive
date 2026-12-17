from p0device import *
data=root('for f in /sys/module/*/notes/.note.gnu.build-id; do printf "%s " "${f%/notes/*}"; od -An -tx1 -v -j16 "$f" | tr -d "[:space:]";echo;done')
x={l.split()[0].split('/')[-1]:l.split()[1] for l in data.splitlines()}
p=dict(v.split() for v in Path('sd02live.tsv').read_text().splitlines())
p.update(aux_bridge="8ae627ccec39acd6a2d4803873488c48a845c546",phy_qcom_qmp_combo="e767e060ade52e8f3b2216d74fc9bf6c31927222",ps5169="1f37d416b7ee6221d65cc4899a2454c73ca6b4e3")
print(len(x),len(p),set(x)^set(p),sum(x.get(k)==v for k,v in p.items()))
check(x==p and len(x)==119,'live IDs differ')
Path('ss01live.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(x.items())))
