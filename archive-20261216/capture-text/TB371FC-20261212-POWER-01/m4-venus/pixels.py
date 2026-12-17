import hashlib, pathlib, re, subprocess, sys
root=pathlib.Path(__file__).resolve().parent
adb=[sys.argv[1],"-s","TB371FC-UNIT-A"]
def call(*args):
    return subprocess.check_output([*adb,*args],timeout=90, text=True, errors="replace")
def shell(cmd):
    return call("shell","cd /dev/c201 && "+cmd)
def push(f):
    call("push",str(f),"/dev/c201/")
    if hashlib.sha256(f.read_bytes()).hexdigest()!=shell("sha256sum "+f.name).split()[0]:
        raise ValueError(f)
out=root/sys.argv[2]
out.mkdir()
for test in sys.argv[3:]:
    size,kind,g=test.split("-")
    w,h=map(int,size.split("x"))
    f=root/"clips"/(test+"."+kind)
    info=f.with_suffix(f.suffix+".info")
    for path in (f,info,f.with_suffix(".mp4")):
        push(path)
    codec="c2.v4l2."+{"h264":"avc","hevc":"hevc"}[kind]+".decoder"
    pix=test+".yuv"
    args=f"{codec} --image-buffer {f.name} {w} {h} 36 {pix} 36 {test}.mp4"
    p=subprocess.run(adb+["shell","cd /dev/c201 && CLASSPATH=/dev/c201/probe.jar app_process /system/bin VenusMediaCodecProbe "+args],capture_output=True,timeout=80,text=True,errors="replace")
    log=p.stdout+p.stderr
    (out/(test+".log")).write_text(log)
    print(test,log[:235],log[-230:],flush=True)
    p.check_returncode()
    if f"PASS component={codec} decoded_frames=36 eos=true" not in log:
        raise ValueError("eos")
    pts=[int(row.split()[2]) for row in info.read_text().splitlines()]
    if re.findall(r"^FRAME (\d+) (-?\d+)$",log,re.M)!=[(str(i),str(t)) for i,t in enumerate(pts)] or len(pts)!=36:
        raise ValueError("pts")
    sz=w*h*3//2
    if int(shell("stat -c %s "+pix))!=sz*36:
        raise ValueError("length")
    dig=shell(f"set -eo pipefail; for i in $(seq 0 35); do dd if={pix} bs={sz} skip=$i count=1 status=none | sha256sum; done")
    (out/(test+".digest")).write_text(dig)
    actual=[r.split()[0] for r in dig.splitlines()]
    expect=[r.split()[-1] for r in f.with_suffix(".hash").read_text().splitlines() if not r.startswith("#")]
    if actual!=expect or len(actual)!=36:
        raise ValueError(["pixel mismatch",[i for i in range(36) if actual[i]!=expect[i]]])
    print(test,"I420 SHA256 36/36")
    shell(f"rm {pix} {f.name} {info.name} {test}.mp4")
