"""Offline compare A17 thermal trip/actuator paths with captured, same-boot kernel data."""
import sys, subprocess as sp, re
from pathlib import Path
from collections import Counter

def check(ok,*problem):
    if not ok:
        raise ValueError(*problem)

def parse(log):
    zones, policies, devices, actual = {}, {}, {}, []
    lines=log.splitlines()
    check(lines[0].startswith('START ') and lines[-1].startswith('END ') and
          lines[0].split()[1]==lines[-1].split()[1],'boot mismatch')
    for line in lines:
        cols=line.split()
        if cols[0]=='COOL':
            _,dev,name,maximum,current=cols
            check(dev not in devices and name not in devices.values() and 0<=int(current)<=int(maximum),line)
            devices[dev]=name
            if name.startswith('cpufreq'):
                policies[name]=int(maximum)
        if cols[0]=='POLICY':
            first,limits,available=line.split(' : ')
            _,key,*ids=first.split()
            name=key.replace('policy','cpufreq-cpu')
            fs=list(map(int,available.split()))
            check(fs==sorted(set(fs)) and len(fs)==policies[name]+1,line)
            check(limits==f'{fs[0]} {fs[-1]}',line)
            check(ids=={'policy0':['0','1','2','3'],'policy4':['4','5','6'],'policy7':['7']}[key],line)
            policies.pop(name)
        if cols[0]=='ZONE':
            _,dev,z,policy,mode,temp=cols
            check(z not in zones and mode=='enabled' and policy=='step_wise',line)
            zones[z]=[]
        if cols[0]=='TRIP':
            _,idx,ty,temp,hyst=cols
            check(int(idx)==len(zones[z]),z,line)
            zones[z].append((ty,int(temp),int(hyst)))
        if cols[0]=='MAP':
            _,ref,idx,weight=cols
            actual.append((z,int(idx),devices[ref.removeprefix('../')],int(weight)))
    check(len(zones)==26 and len(devices)==5 and not policies,'inventory')
    check(zones.pop('mm8013')==[],'battery changed')
    return zones,Counter(actual),set(devices.values())

def decode(dtb):
    def get(*args):
        return sp.check_output(['fdtget',*args],text=True).strip()
    def names(p):return get('-l',dtb,p).split()
    def props(p):return get('-p',dtb,p).split()
    def nums(p,k):return list(map(int,get('-tu',dtb,p,k).split()))
    def num(p,k):
        [n]=nums(p,k)
        return n
    cpus={num('/cpus/cpu@%x'%(i*256),'phandle'):i for i in range(8)}
    gpu=num('/soc/gpu@3d00000','phandle')
    sensors={num('/soc/thermal-sensor@'+addr,'phandle'):addr for addr in ('c263000','c265000')}
    zones,bindings,channels,settings={},[],{},{}
    for z in names('/thermal-zones'):
        path='/thermal-zones/'+z
        h,ch=nums(path,'thermal-sensors')
        channels[z]=(sensors[h],ch)
        settings[z]={k:num(path,k) for k in props(path) if k.startswith('polling-delay')}
        trips,ids=[],{}
        for key in names(path+'/trips'):
            p=path+'/trips/'+key
            if 'phandle' in props(p):
                ids[num(p,'phandle')]=len(trips)
            trips.append((get('-ts',dtb,p,'type'),num(p,'temperature'),num(p,'hysteresis')))
        zones[z]=trips
        mapped=[]
        if 'cooling-maps' in names(path):
            mp=path+'/cooling-maps'
            for m in names(mp):
                p=mp+'/'+m
                trip=ids[num(p,'trip')]
                mapped.append(trip)
                weight=num(p,'contribution') if 'contribution' in props(p) else 0
                spec=nums(p,'cooling-device')
                check(len(spec)%3==0,z,spec)
                group=set()
                for ref,lo,hi in zip(spec[::3],spec[1::3],spec[2::3]):
                    check(lo==hi==0xffffffff,z,spec)
                    group.add('gpu' if ref==gpu else cpus[ref])
                if z.startswith('gpu'):
                    check(group=={'gpu'},z,group)
                    nameset=['devfreq-3d00000.gpu']
                else:
                    check(group==({0,1,2,3} if int(z[3])<4 else {4,5,6,7}),z,group)
                    nameset=['cpufreq-cpu%d'%i for i in [0,4,7] if i in group]
                bindings.extend((z,trip,c,weight) for c in nameset)
        check(sorted(mapped)==[i for i,t in enumerate(trips) if t[0]=='passive'],z,mapped)
    check(len(set(channels.values()))==25,'tsens channels')
    return zones,Counter(bindings),channels,settings

def verify(data,expected,hal):
    zones,links,coolers=parse(data)
    trips,bindings,channels,settings=expected
    check(zones==trips,'trip mismatch',[z for z in zones if zones[z]!=trips.get(z)])
    check(links==bindings,'binding mismatch',links-bindings,bindings-links)
    check(hal.splitlines()[0]==data.splitlines()[0].split()[1] and 'IsStatusOverride: false' in hal and 'ThermalHAL AIDL 3  connected: yes' in hal,'HAL session')
    check(set(re.findall(r'CoolingDevice\{.*?mName=(.*?)\}',hal))==coolers,'HAL coolers')
    limits=re.findall(r'TemperatureThreshold\{mType=(\d+), mName=(.*?), mHotThrottlingThresholds=\[(.*?)\]',hal)
    check(len(limits)==26 and {name for _,name,_ in limits}==set(zones)|{'mm8013'},'HAL zones')
    for ty,name,s in limits:
        check(ty!='3','unexpected SKIN')
        vals=['NaN']*7
        severity=1
        for kind,temp,hyst in zones.get(name,[]):
            index=(severity if kind=='passive' else {'critical':6,'hot':3}[kind])
            if kind=='passive':severity+=1
            vals[index]=str(temp/1000)
        check(s.split(', ')==vals,name,s,vals)
    return Counter(k for z in trips.values() for k,t,h in z),Counter(c for z,i,c,w in bindings.elements()),Counter(tuple(sorted(s.items())) for s in settings.values())

if __name__=='__main__':
    live,build=map(decode,sys.argv[1:3])
    check(live==build,'M3 candidate differs from live DT thermal layout')
    data=Path(sys.argv[3]).read_text()
    hal=Path(sys.argv[4]).read_text()
    print('25 TSENS channels, trip points, cooling limits, polling and bindings match M3')
    print(*verify(data,live,hal),sep='\n')
    print('26 HAL limits, 5 cooling devices, 3 CPU frequency tables match')
