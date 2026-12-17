"""No device access. Compare a proposed media-only attenuation with the installed source."""
from pathlib import Path
from fractions import Fraction
import difflib
import xml.etree.ElementTree as ET

src=Path('<HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution')/'aosp17/device/lenovo/tb371fc/audio'
old=(src/'audio_policy_volumes.xml').read_text(encoding='utf8')
tables=ET.parse(src/'default_volume_tables.xml')
key='volume[@stream="AUDIO_STREAM_MUSIC"][@deviceCategory="DEVICE_CATEGORY_SPEAKER"]'
ref=ET.fromstring(old).findall(key)
assert len(ref)==1 and ref[0].get('ref')=='DEFAULT_DEVICE_CATEGORY_SPEAKER_VOLUME_CURVE'
def pts(e):
    return [tuple(map(int,p.text.split(','))) for p in e.findall('point')]
curve=pts(tables.find("reference[@name='%s']"%ref[0].get('ref')))
assert curve==[(1,-5800),(20,-4000),(60,-1700),(100,0)]
test=curve[:-1]+[(80,-850),(100,-600)]
target='    <volume stream="AUDIO_STREAM_MUSIC" deviceCategory="DEVICE_CATEGORY_SPEAKER"'
start=old.index(target)
end=old.index('/>',start)+2
new=old[:start]+target+'>\n'+''.join(f'        <point>{i},{a}</point>\n' for i,a in test)+'    </volume>'+old[end:]
orig=ET.fromstring(old)
revised=ET.fromstring(new)
assert pts(revised.find(key))==test
for x in [orig,revised]:
    x.remove(x.find(key))
assert ET.tostring(orig)==ET.tostring(revised)
def mb(points,i):
    if not i:return None
    for (lo,y),(hi,z) in zip(points,points[1:]):
        if lo<=i<=hi:return y+Fraction((i-lo)*(z-y),hi-lo)
    raise ValueError(i)
for i in range(1,101):
    v=mb(test,i)
    assert -9600<=v<=mb(curve,i)
    if i<=80:assert v==mb(curve,i)
    if i>1:assert mb(test,i-1)<v
for ui in range(1,16):
    i=100*ui//15
    print(f'{ui:2} {i:3} {float(mb(curve,i))/100:6.2f} {float(mb(test,i))/100:6.2f}')
filename='aosp17/device/lenovo/tb371fc/audio/audio_policy_volumes.xml'
Path('offline-speaker-headroom.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+filename,'b/'+filename)),encoding='utf8',newline='\n')
print("PASS offline only: all 100 curve positions; zero changes to other streams or routes")
