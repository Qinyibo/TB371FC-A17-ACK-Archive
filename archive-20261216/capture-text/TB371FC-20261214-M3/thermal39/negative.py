"""Negative samples in host memory only. No live threshold changes."""
import sys
from pathlib import Path
from verify import decode,verify
live=decode(sys.argv[1])
d,h=(Path(f).read_text() for f in sys.argv[2:])
verify(d,live,h)
def reject(label,old,new,expect):
    assert (old in d) ^ (old in h),label
    try:
        verify(d.replace(old,new,1),live,h.replace(old,new,1))
    except ValueError as e:
        if expect not in str(e):
            raise
        print(label,'REJECT',expect)
    else:
        raise AssertionError(label)
reject('disabled','cpu0-thermal step_wise enabled','cpu0-thermal step_wise disabled','cpu0-thermal')
reject('trip','passive 90000','passive 89000','trip mismatch')
reject('hysteresis','hot 90000 2000','hot 90000 0','trip mismatch')
reject('missing','MAP ../cooling_device2 1 0\n','','binding mismatch')
reject('duplicate','MAP ../cooling_device2 0 0','MAP ../cooling_device2 0 0\nMAP ../cooling_device2 0 0','binding mismatch')
reject('wrong cpu','MAP ../cooling_device0 0 0','MAP ../cooling_device1 0 0','binding mismatch')
reject('wrong gpu trip','MAP ../cooling_device3 0 0','MAP ../cooling_device3 1 0','binding mismatch')
reject('bad policy','300000 403200 518400','300000 518400','policy0')
reject('wrong size','cpufreq-cpu7 19 0','cpufreq-cpu7 18 0','policy7')
reject('wrong threshold','NaN, 90.0, 95.0','NaN, 90.0, 96.0','96.0')
reject('fake skin','mType=2, mName=mm8013, mHot','mType=3, mName=mm8013, mHot','unexpected SKIN')
reject('override','IsStatusOverride: false','IsStatusOverride: true','HAL session')
