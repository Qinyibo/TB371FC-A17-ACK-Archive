"""Offline TB371FC media attenuation test. No sound device, ADB, or sample files."""
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET
import bisect, math, sys, csv

path=Path(sys.argv[1])
target=('AUDIO_STREAM_MUSIC','DEVICE_CATEGORY_SPEAKER')
def load(name):
    doc=ET.parse(path/(name+'-expanded.xml')).getroot()
    assert not list(doc.iter('{http://www.w3.org/2001/XInclude}include'))
    assert doc.find('globalConfiguration').get('speaker_drc_enabled')=='false'
    modules=doc.find('modules')
    primary=modules.find("module[@name='primary']")
    assert primary.findtext('defaultOutputDevice')=='Speaker'
    assert primary.find("devicePorts/devicePort[@type='AUDIO_DEVICE_OUT_SPEAKER']") is not None
    volumes={}
    refs={}
    for e in doc.findall('./volumes/reference'):
        key=e.attrib['name']
        assert key not in refs
        refs[key]=e
    for e in doc.findall('./volumes/volume'):
        key=(e.attrib['stream'],e.attrib['deviceCategory'])
        assert key not in volumes
        curve=refs[e.attrib['ref']] if 'ref' in e.attrib else e
        vals=[tuple(int(q) for q in v.text.split(',')) for v in curve.findall('point')]
        assert vals and all(len(v)==2 for v in vals)
        volumes[key]=vals
    return volumes
# The index equation and interpolation follow A17 VolumeCurve.cpp.
def gain(points,i,low,high):
    assert low<high
    if i<low and i==0:return None
    i=max(low,min(high,i))
    steps=points[-1][0]-points[0][0]+1
    pos=steps*(i-low)//(high-low)
    k=bisect.bisect_left([n for n,v in points],pos)
    if k==len(points):return Fraction(points[-1][1],100)
    if k==0:return Fraction(points[0][1],100) if pos==points[0][0] else None
    x,y=points[k-1]
    u,v=points[k]
    return (Fraction(y)+Fraction((pos-x)*(v-y),u-x))/100

orig=load('before')
new=load('after')
assert orig.keys()==new.keys()
assert [k for k in orig if orig[k]!=new[k]]==[target]
a,b=orig[target],new[target]
assert len(b)==5 and all(i[0]<j[0] and i[1]<j[1] for i,j in zip(b,b[1:]))
print('resolved curves',len(orig),'only change',target)
print('before',a,'after',b)
checks=0
for lo in (0,1):
    for hi in range(2,101):
        prev=None
        for i in range(hi+2):
            old,cur=(gain(c,i,lo,hi) for c in (a,b))
            assert (cur is None)==(old is None)
            if cur is None:continue
            assert cur<=old and cur<=-6
            if (i-lo)*5 <= (hi-lo)*4:assert cur==old
            if prev is not None:assert prev<=cur
            if i>=hi:assert cur==-6
            prev=cur
            checks+=1
print('nonmuted index cases',checks,'min=0,1 max=2..100; mute, monotonic, max and overshoot PASS')
for i in range(12,16):
    before,after=(float(gain(c,i,0,15)) for c in (a,b))
    print('index %2d before %6.3f dB after %6.3f dB change %6.3f dB' % (i,before,after,after-before))
print('maximum linear sample ratio',round(10**(-6/20),6))
print('No acoustic output or distortion result inferred.')
