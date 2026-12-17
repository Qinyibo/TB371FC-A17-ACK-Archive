from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]); dest=Path(sys.argv[2])
s=p.read_text('utf-8'); old='''                    cb_blk[r * 8 + c] = (int32_t)uv_row[sx * 2 + 0] - 128;
                    cr_blk[r * 8 + c] = (int32_t)uv_row[sx * 2 + 1] - 128;'''
new='''                    cb_blk[r * 8 + c] = jpeg_full_chroma_centered(uv_row[sx * 2 + 0]);
                    cr_blk[r * 8 + c] = jpeg_full_chroma_centered(uv_row[sx * 2 + 1]);'''
anchor='static size_t encode_nv12_to_jpeg('
fn='''// This NV12 buffer uses BT.601 studio swing; JPEG readers expect full swing.
static int32_t jpeg_full_chroma_centered(uint8_t sample) {
    const int32_t d = (int32_t)sample - 128;
    const int32_t scaled = (d * 255 + (d < 0 ? -112 : 112)) / 224;
    return std::clamp(scaled, -128, 127);
}

'''
assert s.count(old)==1 and s.count(anchor)==1
out=dest/p.name; out.write_text(s.replace(old,new).replace(anchor,fn+anchor),encoding='utf-8',newline='\n')
assert out.read_text('utf-8').replace(fn,'').replace(new,old)==s
def center(v):
 d=v-128
 return max(-128,min(127,int((d*255+(-112 if d<0 else 112))/224)))
assert [center(v) for v in (16,128,240)]==[-128,0,127]
assert all(center(v)<=center(v+1) for v in range(256-1))
def rgb(r,g,b,fix):
 y=max(16,min(235,((66*r+129*g+25*b+128)>>8)+16))
 u=max(16,min(240,((-38*r-74*g+112*b+128)>>8)+128))
 v=max(16,min(240,((112*r-94*g-18*b+128)>>8)+128))
 y=max(0,min((y-16)*298+128,65280))>>8
 u,v=(center(u),center(v)) if fix else (u-128,v-128)
 return tuple(max(0,min(255,round(c))) for c in (y+1.402*v,y-.344136*u-.714136*v,y+1.772*u))
cases=[(255,255,255),(128,128,128),(255,128,0),(238,123,31),(0,0,255)]
for x in cases: print(x,rgb(*x,False),rgb(*x,True))
def err(x,y):return sum(abs(a-b) for a,b in zip(x,y))
assert err(cases[2],rgb(*cases[2],True)) < err(cases[2],rgb(*cases[2],False))
assert all(rgb(*x,True)==rgb(*x,False) for x in cases[:2])
print('PHOTO_CHROMA_SYNTHETIC_PASS',hashlib.sha256(out.read_bytes()).hexdigest())