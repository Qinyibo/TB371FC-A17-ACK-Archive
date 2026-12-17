import json,sys,time,runpy
h=runpy.run_path("m1-kernel-gate.py")
root,run,check,expect,fb,fast=[h[k] for k in ("root","run","check_file","require","fastcheck","fast")]
dir=root/"m2-baseline-01"
source=(root/"m3-memory/boot-ion01.img",40935424,"f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493")
target=(root/"m4-venus/boot-venus01.img",40935424,"a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240")
vendor=(dir/"services/vendor-svc03.img",555429888,"86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944")
op,=sys.argv[1:]
gate=dir/"services/venus01-preflight.json"
if op=="preflight":
    h["check_power"]()
    check(*source,"by-name/boot_a")
    check(*vendor,"mapper/vendor_a")
    check(*target)
    expect(run("shell","cat /sys/module/tb371fc_smb1396_pps/parameters/enable")=="N","pump")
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
    with (dir/"services/venus01-flash.txt").open("x") as f:
        print(meta,file=f,flush=True)
        result=fast("flash","boot_a",str(target[0]))
        print(result,file=f,flush=True)
        print(result,flush=True)
        expect(result.count("OKAY")>=2,"flash status")
else:
    sys.exit("expected preflight or flash")
