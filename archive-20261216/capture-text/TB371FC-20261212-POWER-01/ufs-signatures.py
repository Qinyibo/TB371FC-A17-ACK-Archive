"""Read only filesystem signatures and current slot. Never mount or change a block device."""
from gate2 import run,battery,root
import sys
mode=sys.argv[1]
assert mode in ('recovery','device') and __debug__
battery(mode)
for name,node,size,offset,count,sig in [
    ('persist','sda2',33554432,1080,2,'53ef'),
    ('modem_a','sde4',414187520,54,8,'4641543136202020'),
    ('dsp_a','sde9',67108864,1080,2,'53ef'),
    ('bluetooth_a','sde5',1048576,54,8,'4641543136202020')]:
    path='/dev/block/by-name/'+name
    actual=run('shell','readlink -f '+path)
    assert actual=='/dev/block/'+node,(actual,node)
    got=int(run('shell','blockdev --getsize64 '+path))
    assert got==size,(got,size)
    signature=''.join(run('shell',f'od -An -tx1 -j{offset} -N{count} {path}').split())
    assert signature==sig,(name,sig,signature)
    print(name,node,got,offset,signature)
if mode=='device':
    print(run('shell','ls -l /dev/block/bootdevice;cat /proc/1/mountinfo |grep -E " /(mnt/vendor/persist|vendor/firmware_mnt|vendor/dsp|vendor/bt_firmware) "'))
