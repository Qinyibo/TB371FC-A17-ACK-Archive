import os,subprocess as sp,sys
from pathlib import Path
p=Path('random-1g.bin')
with p.open('xb') as f:
 for n in range(128):
  f.write(os.urandom(8*1024*1024))
try:
 sp.run([sys.executable,'-u','link-gb.py',sys.argv[1],sys.argv[2],'gib'],check=True,timeout=360)
finally:
 p.unlink()
