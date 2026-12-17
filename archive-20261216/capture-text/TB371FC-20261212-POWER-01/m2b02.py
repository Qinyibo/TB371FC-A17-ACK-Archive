import json,sys,time,runpy
h=runpy.run_path("m1-kernel-gate.py")
root,run,check,expect,fb,fast=[h[k] for k in ("root","run","check_file","require","fastcheck","fast")]
dir=root/"m2-baseline-01"
source=(root/"m1-pmic-01/boot-static01.img",64135168,"7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191")
target=(dir/"boot-m2b02.img",40935424,"e438ab5dc15cfca0673972ca1eab6937b01b5b6629df6c6dddd981d317bc2fc8")
vendor=(dir/"vendor-m2v01.img",556978176,"5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d")
op,=sys.argv[1:]
gate=dir/"m2b02-preflight.json"
if op=="preflight":
    h["check_power"]()
    check(*source,"by-name/boot_a")
    check(*vendor,"mapper/vendor_a")
    check(*target)
    layout={"metadata":("sda11",16777216),"userdata":("sda15",112170184704),"xbl_a":("sdb1",3670016),"xbl_config_a":("sdb2",131072),"boot_a":("sde11",100663296),"boot_b":("sde34",100663296)}
    for part,(node,size) in layout.items():
        data=run("shell","set -eu;readlink -f /dev/block/by-name/"+part+";cat /sys/class/block/"+node+"/size")
        name,sectors=data.split()
        expect(name=="/dev/block/"+node and int(sectors)*512==size,part)
    cap,uv,ua=h["check_power"]()
    with gate.open("x") as f:
        json.dump(dict(soc=cap,uv=uv,when=time.time(),layout=layout,sha=target[2]),f)
    run("reboot","bootloader",timeout=30)
    fb()
elif op=="flash":
    state=json.loads(gate.read_text())
    expect(0<=time.time()-state["when"]<180 and state["sha"]==target[2],"stale")
    check(*source)
    check(*target)
    meta=fb()
    with (dir/"m2b02-flash.txt").open("x") as f:
        print(meta,file=f,flush=True)
        result=fast("flash","boot_a",str(target[0]))
        print(result,file=f,flush=True)
        print(result,flush=True)
        expect(result.count("OKAY")>=2,"flash status")
else:
    sys.exit("expected preflight or flash")
