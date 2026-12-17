from pathlib import Path
for src,target in [('r3aff.py','r3vk.py'),('p0device.py','r3device.py'),('p0chain.sql','r3chain.sql'),('r3draw.py','r3cdraw.py'),('p0hot.py','r3hot.py')]:
 s=Path(src).read_text()
 for old,new in [('15810','19617'),('15823','19670'),('16363','20176'),('16438','20276'),('16415','20231'),('16195','20035'),('r3orig','r3vkorig'),('r3on','r3vkon'),('from p0device','from r3device')]:
  s=s.replace(old,new)
 Path(target).write_text(s)
