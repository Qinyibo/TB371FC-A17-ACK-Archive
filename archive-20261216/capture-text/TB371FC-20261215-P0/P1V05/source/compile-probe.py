from pathlib import Path
import os,subprocess as sp,shlex
base=Path(os.environ['VENC'])
cmd=shlex.split((base/'c2.cmds').read_text().splitlines()[0])
assert cmd[0].startswith('PWD=') and cmd[-1].endswith('V4L2ComponentStore.cpp')
entry=os.environ['ENTRY']
cc=[x for x in cmd[1:cmd.index('-MD')] if x not in ('-flto=thin','-fsplit-lto-unit')]+['-fPIE','-o',str(base/(entry+'.o')),str(base/(entry+'.cpp'))]
sp.run(cc,check=True)
lib=Path(os.environ['UG'])/'mounted/lib64'
ndk=Path(os.environ['NDK'])
sp.run([ndk/'bin/aarch64-linux-android36-clang', '-Wl,-z,max-page-size=16384','-fPIE','-pie',base/(entry+'.o'),'-Wl,--as-needed',base/'candidate-out/libv4l2_codec2_v4l2.so',base/'candidate-out/libv4l2_codec2_components.so',lib/'libcodec2_vndk.so',lib/'libcodec2.so',lib/'libutils.so',lib/'libc++.so','-o',base/entry],check=True)
