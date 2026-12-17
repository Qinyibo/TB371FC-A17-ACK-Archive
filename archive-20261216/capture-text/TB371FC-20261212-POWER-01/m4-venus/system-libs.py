import subprocess,sys,hashlib
from pathlib import Path
root=Path("m4-venus")
dst=root/'llndk'
dst.mkdir()
for lib in ['libEGL.so','libbinder_ndk.so','libc.so','libdl.so','liblog.so','libm.so','libmediandk.so','libnativewindow.so','libsync.so','libvndksupport.so']:
    data=subprocess.check_output(['D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe','-s','TB371FC-UNIT-A','exec-out','cat','/system/lib64/'+lib],timeout=12)
    if data[:5]!=b'\x7fELF\x02':sys.exit(lib)
    (dst/lib).open('xb').write(data)
    print(hashlib.sha256(data).hexdigest(),lib)
