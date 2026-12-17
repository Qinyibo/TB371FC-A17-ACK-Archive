from pathlib import Path
import sys, hashlib, runpy, importlib.util
here=Path(__file__).resolve().parent
power=Path("D:/capture/TB371FC-20261212-POWER-01")
ep=power/'unified-1213/board-1213/boot-source/native-ssc-11'
aosp=Path("//wsl.localhost/Ubuntu-24.04/mnt/aosp17")
sys.path.insert(0,str(power))
from gate2 import run,battery,sn,adb
k=runpy.run_path(str(power/'m1-kernel-gate.py'))
spec=importlib.util.spec_from_file_location('vendor',power/'m1-vendor.py')
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
for f in [power/'m1-kernel-gate.py',power/'gate2.py',power/'m1-vendor.py',v.script,Path(__file__)]:
    f.read_text(encoding='ascii')
check=k['check_file']
fast=k['fast']
fastcheck=k['fastcheck']
b20=(ep/'boot-afe20.img',31338496,'565217dcfd7585098814e79d49db6c3afa0b2728a502f0547663f12a872b5f59')
v21=(ep/'vendor-a17-21.raw',105164800,'7bee1e31878baf7cc16d9cfa40b0a8cc7e0e6711b50485fba96e1fb91e6829a3')
w24=(aosp/'tb371fc-wlan24.1VsfpCnZ/vendor.raw',105164800,'a4ca08bc42d508c15d14af46d956a9e0ad309729c8d492b6ccf68c3b51b8c916')
b23=(aosp/'tb371fc-m3-23.P5Q9BtRP/release/boot/boot.img',31592448,'c21504541e882fceb34b446357e0524d59d71a3fac5710c8c5badf3d19115ebb')
v23=(aosp/'tb371fc-native23.k7rzv1Ee/vendor.raw',105209856,'9338e6f6d033891150550c56db0fc4f50dfb773543189d095b3695fca10389dd')
b49=(aosp/'tb371fc-m3-23.P5Q9BtRP/sound49/boot/boot.img',31592448,'de7e43ca99b9ca10a8c0022d5c33827d8fb1ec6d013bcc8706f401b09de79169')
b59=(aosp/'tb371fc-m3-23.P5Q9BtRP/boot59/boot/boot.img',31608832,'2129085a0bcb56129c13f45178f5c26fbde8c7e23f24b655565ea2d2c3f7c541')
v25=(aosp/'tb371fc-native25.ScCbLdec/vendor.raw',105193472,'daba69dbf111297ccb9d389da1ae6efed9dfe29fa012e99ed60e6ea55b8579e7')
v50=(aosp/'tb371fc-m3-23.P5Q9BtRP/health50/pack.l3HK2Ux1/vendor.raw',105213952,'04c30eb7fd3a545287d3ced49c8c6c2436340cdf251848d0a05ed14ed8c46aa7')
v51=(aosp/'tb371fc-m3-23.P5Q9BtRP/power51/pack.ZjRPdZ3t/vendor.raw',105234432,'eace9ed09a6ceb3e36a20bdccce8f3bd5715b44cc72638017d6be56a723a5e95')
v53=(aosp/'tb371fc-m3-23.P5Q9BtRP/health50/pack.l3ZjyV2e/vendor.raw',105234432,'de7a9f9147009a4819023a4399fbbfc75b90db28097ef88b991586f80ac09ad9')
v54=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus54/pack.ono5RfkY/vendor.raw',105213952,'8c5070c4a09b2a4c52074d8310101cd48e778c90f85dab3d1d343fd17016a0fd')
v55=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus55/pack.5xmo7Di1/vendor.raw',105213952,'4606d337d7d5d624250b704874c27ac8d83a1fc8bd98cb6d231ee4022e0b516d')
v56=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus56/pack.yBCKeHyq/vendor.raw',105213952,'d3d042a42e91f9bc395f20ca04806431c7bfb5f6bfba10466d8d55e184bd80be')
v57=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus57/pack.CQ6L3WYE/vendor.raw',105213952,'6a6061f2ace3177748b211e5750e52d9ec87df4a5e76e57d3145727255324b1f')
v58=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus58/pack.rMP4Z8jO/vendor.raw',105213952,'7a5ef4a4f15fe14da9226c88c1a52061893b3c001ebcf29b0ac8f8aa3c3ad1eb')
v59=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus59/pack.TNS5Nv9O/vendor.raw',105213952,'d42adaaa6bbd1bbd7511e7f63424106ae89d3f1051119e31ca3b5249eb1b72d3')
v60=(aosp/'tb371fc-m3-23.P5Q9BtRP/venus60/pack.lR9My8YA/vendor.raw',105213952,'c487ad586cd77e3dc600fdff9b71f0f43c202d887f3df7960d9f9ad30908b6eb')
def identity(boot,vendor):
    check(*boot,'by-name/boot_a')
    check(*vendor,'mapper/vendor_a')
def device(boot,vendor):
    s,uv,_=battery('device')
    if s<10 or uv<3650000:raise SystemExit('power')
    state=run('shell','getprop ro.product.device;getprop sys.boot_completed;getprop ro.boot.verifiedbootstate;getprop ro.boot.slot_suffix;bootctl get-current-slot;bootctl is-slot-marked-successful 0;cat /sys/class/power_supply/smb1396-cp/online')
    if state.split()!=['tb371fc','1','orange','_a','0','1','0']:raise SystemExit(state)
    identity(boot,vendor)
    print('Android',state.split(),run('shell','cat /proc/sys/kernel/random/boot_id /proc/uptime'),flush=True)
if __name__=='__main__':
    for file in (w24,b23,v23):check(*file)
    device(b20,v21)
