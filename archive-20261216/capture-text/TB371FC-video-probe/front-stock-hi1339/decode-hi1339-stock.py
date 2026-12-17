#!/usr/bin/env python3
"""Read only the two verified TB371FC HI1339 sensor tables; does not access hardware."""
import collections
import hashlib
import json
import pathlib
import struct

ROOT=pathlib.Path(__file__).resolve().parent
HASHES={
    'ofilm':'99ff4c931a7018c77cf79e71e0b677c9b22caf3379f9134192b132c8be131a0b',
    'txd':'351dcae4ff3f124e1de31a0440a47997131074da71989b79006357268694c6a5',
}

def unpack(b, offset, n):
    return struct.unpack_from('<'+'Q'*n,b,offset)

def decode(supplier,digest):
    p=ROOT/f'com.qti.sensormodule.AX6637_{supplier}_hi1339_front.bin'
    b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==digest
    assert b[:20]==b'QTI Chromatix Header' and struct.unpack_from('<I',b,28)[0]==len(b)
    directory,count=struct.unpack_from('<II',b,0x98)
    assert (directory,count)==(0xa0,3)
    typ,_,index,_,indexsize,_=struct.unpack_from('<IIIIII',b,directory)
    typ2,_,values,_,vsize,_=struct.unpack_from('<IIIIII',b,directory+24)
    assert typ==0 and typ2==1 and index+indexsize==values and values+vsize<=len(b)
    assert indexsize%72==0
    rows={}
    for cursor in range(index,values,72):
        row,=unpack(b,cursor,1)
        name=b[cursor+8:cursor+40].split(b'\0')[0].decode()
        off,length=unpack(b,cursor+56,2)
        assert off+length<=vsize
        assert row not in rows
        rows[row]=name,b[values+off:values+off+length]
    assert rows[1][0]=='sensorDriverData'
    root=unpack(rows[1][1],0,10)
    assert root[5:10]==(0x40,2,2,0x0716,0x1339)
    def regs(row):
        name,data=rows[row]
        assert name=='regSetting' and len(data)%80==0
        operations=[]
        for i in range(0,len(data),80):
            slave_count,slave,addr,ndata,v,dt,at,op,ndelay,delay=unpack(data,i,10)
            assert rows[slave][0]=='slaveAddr' and len(rows[slave][1])==slave_count*8
            assert rows[v][0]=='registerData' and len(rows[v][1])==ndata*8
            assert rows[delay][0]=='delayUs' and len(rows[delay][1])==ndelay*8
            operations.append({
                'address':addr,'data':list(unpack(rows[v][1],0,ndata)),
                'slave':list(unpack(rows[slave][1],0,slave_count)),
                'data_type':dt,'address_type':at,'op':op,
                'delay_us':list(unpack(rows[delay][1],0,ndelay)),
            })
        return operations
    blocks=[(i,regs(i)) for i,(name,data) in rows.items() if name=='regSetting']
    lanes=[unpack(v,0,1)[0] for n,v in rows.values() if n=='laneAssign']
    power=[list(unpack(v,0,len(v)//8)) for n,v in rows.values() if n=='powerSetting']
    number_modes=[len(v)//32 for n,v in rows.values() if n=='streamConfiguration']
    stream=[list(unpack(v,0,len(v)//8)) for n,v in rows.values() if n=='streamConfiguration']
    return {'chip_id_register':root[8],'chip_id':root[9], 'i2c_7bit':root[5]>>1,
            'lane_assign':lanes,'power_raw':power,'stream_configuration_raw':stream,'register_blocks':blocks}

def main():
    decoded={s:decode(s,h) for s,h in HASHES.items()}
    a,b=decoded.values()
    for k in ['chip_id','chip_id_register','i2c_7bit','lane_assign','power_raw','stream_configuration_raw']:
        assert a[k]==b[k],k
    print('SHARED ID_REG=%#06x ID=%#06x I2C_7BIT=%#x LANES=%s'%(a['chip_id_register'],a['chip_id'],a['i2c_7bit'],a['lane_assign']))
    for k in ('power_raw','stream_configuration_raw'):
        print(k,a[k])
    for s,p in decoded.items():
        for row,items in p['register_blocks']:
            dist=collections.Counter((i['op'],i['address_type'],i['data_type'],len(i['data'])) for i in items)
            print(s, 'table',hex(row),'registers',len(items),'format',dict(dist),'head',[(hex(i['address']),i['data'],i['delay_us']) for i in items[:2]])
        (ROOT/(s+'-decoded-stock.json')).write_text(json.dumps(p,indent=1)+'\n')
    for (row_a, t_a),(row_b,t_b) in zip(a['register_blocks'],b['register_blocks']):
        print('TABLE_CROSS_CHECK',hex(row_a),hex(row_b),len(t_a), 'IDENTICAL' if t_a==t_b else 'DIFFERENT')
if __name__=='__main__': main()
