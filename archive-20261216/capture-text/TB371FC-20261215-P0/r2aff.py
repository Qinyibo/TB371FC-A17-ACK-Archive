from r2threads import *
grp='/dev/cpuset/r2-display'
def masks():
 return root('cat /dev/cpuset/{system-background,restricted}/cpus').split()
def ids(rows):return {r['tid']:(r['cpuset'],r['affinity']) for r in rows}
def restore():
 orig=ids(list(csv.DictReader(open('r2orig.threads'))))
 cur=scan()
 check(set(orig)==set(ids(cur)),'thread change; inspect')
 cmds=['echo 0-7 > /dev/cpuset/'+x+'/cpus' for x in ('system-background','restricted')]
 for t,(g,m) in orig.items():
  check(m=='0-7' and g in ('/','/system-background'),g)
  cmds.append(f'echo {t} > /dev/cpuset{g}/tasks')
 cmds+=['taskset -ap ff 15810','taskset -ap ff 355','rmdir '+grp]
 root('; '.join(cmds))
 check(masks()==['0-7','0-7'] and orig==ids(scan()),'restore')
 print('restored',len(orig))
def verify(rows):
 check(masks()==['0-3','0-3'],'masks')
 check(all(r['cpuset']=='/r2-display' and r['affinity']=='4-7' for r in rows),ids(rows))
 check({r['pid'] for r in rows}=={'15810','355'},'ids')
 print('display',len(rows),'4-7')
if sys.argv[1]=='apply':
 orig=save('r2orig')
 check(masks()==['0-7','0-7'] and ids(orig)==ids(list(csv.DictReader(open('r2base.threads')))),'changed')
 check(all(r['affinity']=='0-7' for r in orig),'affinity')
 root('mkdir '+grp)
 try:
  root('cd '+grp+'; echo 0 > mems; echo 4-7 > cpus; echo 15810 > cgroup.procs; echo 355 > cgroup.procs; taskset -ap f0 15810; taskset -ap f0 355; echo 0-3 > ../system-background/cpus; echo 0-3 > ../restricted/cpus')
  verify(save('r2on'))
 except BaseException:
  restore()
  raise
elif sys.argv[1]=='restore':restore()
elif sys.argv[1]=='verify':verify(scan())
else:raise ValueError(sys.argv)
