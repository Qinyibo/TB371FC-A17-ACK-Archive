from gate2 import adb,sn,run,root
import subprocess as sp, hashlib
d=root/'m2-baseline-01/services/abi'
d.mkdir()
for lib in ['libc','libdl','libm','libdl_android','ld-android','libselinux','libpcre2','liblog','libbase','libc++','libutils','libcutils','libpackagelistparser']:
    name=lib+'.so'
    f=run('shell','readlink -f /system/lib64/'+name)
    expect=run('shell','sha256sum '+f).split()[0]
    sp.run([adb,'-s',sn,'pull',f,str(d/name)],capture_output=True,check=True,timeout=10)
    if hashlib.sha256((d/name).read_bytes()).hexdigest()!=expect:
        raise ValueError(name)
    print(name,expect[:12])
