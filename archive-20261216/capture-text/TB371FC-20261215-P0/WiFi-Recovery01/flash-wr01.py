from wr01check import check,run,image,time,sys
with open("flash-wr01.log","x",encoding="ascii") as log:
 sys.stdout=log
 check()
 t=time.monotonic()
 s=run("flash","boot_a",str(image),limit=35)
 if "Writing 'boot_a'" not in s or s.count("OKAY")<2:raise ValueError("incomplete")
 print("flash duration",time.monotonic()-t,flush=True)
 print("reboot",time.time(),time.monotonic(),flush=True)
 run("reboot",limit=12)
