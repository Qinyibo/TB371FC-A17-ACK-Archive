import pathlib, subprocess, sys, tempfile, shutil
p, b, t = map(pathlib.Path,sys.argv[1:])
q=p/"SIXTH-REVIEW"
pd=p/"PD5-CANDIDATE"
a=[b/"unified-board-full.dtb",b/"dtbo_a.img",pd/"pd5.dtbo",t/"torch.dtbo"]
def run(args, rc, expected):
 x=subprocess.run([sys.executable,"-B",str(q/"audit-combined-standalone.py"),*map(str,args)],capture_output=True,text=True)
 assert x.returncode==rc and expected in x.stdout+x.stderr,(x.returncode,x.stdout,x.stderr,expected)
 assert "AUTHORIZED" not in x.stdout+x.stderr
 print("PASS",expected, "exit",rc)
with tempfile.TemporaryDirectory() as tmp:
 w=pathlib.Path(tmp)
 renamed=w/"safe-release.img"; shutil.copyfile(pd/"boot-unified-pd5-TEST.img",renamed)
 altered=w/"boot_a-unified-full.img"; shutil.copyfile(b/"boot_a-unified-full.img",altered)
 with altered.open("r+b") as out:
  out.seek(4096); first=out.read(1); out.seek(4096); out.write(bytes([first[0]^1]))
 run([*a,pd/"boot-unified-pd5-TEST.img"],3,"BLOCKED_WITHDRAWN_PD5")
 run([*a,renamed],3,"BLOCKED_WITHDRAWN_PD5")
 run([*a,altered],3,"BLOCKED_UNVERIFIED_OR_MIXED")
 run([*a,b/"boot_a-unified-full.img"],3,"BASELINE_REFERENCE_ONLY")
 run([a[0],a[1],a[3],a[2],renamed],1,"unrecognized audit inputs")
 run([a[0],b/"ordinary-boot.dtbo",a[2],a[3],renamed],1,"unrecognized audit inputs")
 run([*a,q/"fake.py",renamed],1,"usage:")
print("7/7 negative/reference tests; no case returned success or touched a device")
