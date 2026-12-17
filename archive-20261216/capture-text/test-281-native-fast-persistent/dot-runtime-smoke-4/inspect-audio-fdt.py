from pathlib import Path
import struct, re, sys, json
fdt=Path(sys.argv[1]).read_bytes()
magic,total,offs,stroff,_,_,_,_,strsize,ssize=struct.unpack_from(">10I",fdt)
assert magic==0xd00dfeed and total<=len(fdt) and offs+ssize<=total and stroff+strsize<=total
table=fdt[stroff:stroff+strsize]
ptr=offs
stack=[]
nodes={}
def text(v):
    return [s.decode("ascii","replace") for s in v.rstrip(b"\0").split(b"\0")] if v else []
while ptr<offs+ssize:
    tok=struct.unpack_from(">I",fdt,ptr)[0]
    ptr+=4
    if tok==1:
        j=fdt.index(0,ptr)
        stack.append(fdt[ptr:j].decode("ascii"))
        ptr=(j+4)&~3
        nodes["/".join(stack) or "/"]={}
    elif tok==2:
        stack.pop()
    elif tok==3:
        n,k=struct.unpack_from(">II",fdt,ptr)
        ptr+=8
        name=table[k:table.index(0,k)].decode("ascii")
        nodes["/".join(stack) or "/"][name]=fdt[ptr:ptr+n]
        ptr=(ptr+n+3)&~3
    elif tok==4: pass
    elif tok==9: break
    else: raise ValueError(f"Unexpected FDT token {tok}")
def status(props):
    return text(props.get("status",b"okay\0"))[0]
def show(path):
    n=nodes[path]
    levels=path.split("/")[1:]
    ancestors=["/"+"/".join(levels[:i]) for i in range(1,len(levels))]
    return {"node":path,"compatible":text(n.get("compatible")),"status":status(n),"blocked_parent":[a for a in ancestors if a in nodes and status(nodes[a]) not in ("ok","okay")]}
rx=re.compile(r"tfa98|tfa9894|wcd93|soundwire|lpass|q6afe|q6asm|q6apm|q6routing|adsp|sound-card|(?:^|/)sound(?:@|$)|(?:^|/)audio(?:@|$)",re.I)
result=[show(path) for path,p in nodes.items() if rx.search(path+" "+" ".join(text(p.get("compatible"))))]
print(json.dumps(result,indent=2))
