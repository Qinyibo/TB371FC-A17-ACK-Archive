import contextlib,io,runpy,sys,struct,json
from pathlib import Path
p=Path(__file__).resolve().parent
raw=p/'runtime-fdt.dtb'
sys.argv=[str(p.parent/'dot-runtime-smoke-4'/'inspect-audio-fdt.py'),str(raw)]
with contextlib.redirect_stdout(io.StringIO()):
    aud=runpy.run_path(sys.argv[0])
nodes=aud['nodes']
def cells(data):
    return struct.unpack('>'+'I'*(len(data)//4),data)
def big(data):
    return int.from_bytes(data,'big')
n=nodes['/soc@0/remoteproc@17300000']
ref=cells(n['memory-region'])[0]
matches=[(path,m) for path,m in nodes.items() if big(m.get('phandle',b''))==ref]
assert len(matches)==1
name,m=matches[0]
parent=nodes[name.rsplit('/',1)[0]]
ac=big(parent['#address-cells']); sc=big(parent['#size-cells'])
rb=m['reg']; assert len(rb)==4*(ac+sc)
start=big(rb[:4*ac]); size=big(rb[4*ac:])
fw=(p/'payload/adsp.mdt').read_bytes()
assert fw[:6]==b'\x7fELF\x01\x01'
phoff=struct.unpack_from('<I',fw,28)[0]
ents,count=struct.unpack_from('<HH',fw,42)
loads=[]
for i in range(count):
    tp, off, v, addr, fs, ms, fl, al=struct.unpack_from('<8I',fw,phoff+i*ents)
    if tp==1 and (fl & (7<<24)) != (2<<24) and ms:
        loads.append((i,addr,fs,ms,fl))
lo=min(x[1] for x in loads); hi=max(x[1]+x[3] for x in loads)
reloc=any(x[4]&(1<<27) for x in loads)
result={'reserved_node':name,'reserved_start':hex(start),'reserved_size':size,'min_paddr':hex(lo),'max_mem_end':hex(hi),'required_raw_span':hi-lo,'span_fits':hi-lo<=size,'relocatable':reloc,'load_segments':len(loads)}
(p/'adsp-reserved-memory-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
