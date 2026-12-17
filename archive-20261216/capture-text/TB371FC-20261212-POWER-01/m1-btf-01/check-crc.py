import shlex, subprocess as sp,sys
from pathlib import Path
dirs=list(map(Path,sys.argv[1:]))
def inspect(d,n,extra):
    arg=shlex.split((d/'kernel/module/.version.o.cmd').read_text().splitlines()[0].split(':=')[1])
    assert arg[0]=='clang' and arg[-4]=='-c'
    cmd=[a for a in arg[:-4] if not a.startswith('-Wp,-MMD,')]+['-E','-D__GENKSYMS__']+extra+[arg[-1]]
    cpp=sp.check_output(cmd,cwd=d)
    out=sp.check_output([d/'scripts/genksyms/genksyms','-T',n+'.symtypes'],input=cpp)
    print(n,out.decode().strip())
    return {l.split()[0]:l for l in Path(n+'.symtypes').read_text().splitlines()}
a=inspect(dirs[0],'original',[])
b=inspect(dirs[1],'btf',[])
from difflib import unified_diff
for k in sorted(set(a)|set(b)):
    if a.get(k)!=b.get(k):print(k,' '.join(t[:100] for t in unified_diff(a.get(k,'').split(),b.get(k,'').split(),n=1) if not t.startswith(('--','++','@@')))[:180])
