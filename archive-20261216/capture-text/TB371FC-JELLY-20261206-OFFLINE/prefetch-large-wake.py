from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import re,subprocess,hashlib,time
root=Path(r'D:\capture\TB371FC-JELLY-20261206-OFFLINE\maven-cache\central')
u='https://repo.maven.apache.org/maven2/'
ks=['org/jetbrains/kotlin/kotlin-compiler-embeddable/2.1.10/kotlin-compiler-embeddable-2.1.10.jar','org/xerial/sqlite-jdbc/3.41.2.2/sqlite-jdbc-3.41.2.2.jar']
def curl(*a):
 return subprocess.check_output(['curl.exe','--noproxy','*','-fsSL','--retry','1','--max-time','75',*a],stderr=subprocess.STDOUT)
def main(key):
 path=root/key
 sha=curl(u+key+'.sha1').decode().strip().split()[0]
 def good():return path.is_file() and hashlib.sha1(path.read_bytes()).hexdigest()==sha
 if good(): print('Already verified',path.name,flush=True);return
 h=curl('-I',u+key).decode()
 size=int(re.search(r'^Content-Length:\s*(\d+)',h,re.M|re.I).group(1))
 chunks=[(a,min(a+4194304,size)-1) for a in range(0,size,4194304)]
 def fetch(pair):
  a,b=pair; v=curl('--range',f'{a}-{b}',u+key); assert len(v)==b-a+1,(pair,len(v));return v
 with ThreadPoolExecutor(max_workers=7) as f: raw=b''.join(f.map(fetch,chunks))
 assert hashlib.sha1(raw).hexdigest()==sha
 path.parent.mkdir(parents=True,exist_ok=True)
 if not good():
  tmp=path.with_suffix('.prefetch-wake-verified')
  tmp.write_bytes(raw); tmp.replace(path)
 print('Verified',path.name,size,flush=True)
with ThreadPoolExecutor(max_workers=2) as f:list(f.map(main,ks))

