from pathlib import Path
import os,subprocess
here=Path(os.environ["K"])/'include/linux/usb'
dp=(here/'typec_dp.h').read_text()
types=(here/'typec_altmode.h').read_text()
orientation=(here/'typec.h').read_text()
new=Path('fsa4480.c').read_text()
old=Path('fsa4480.base').read_text()
def enum(s,key):
 pos=s.index(key)
 return s[s.rindex('enum ',0,pos):s.index('};',pos)+2]+'\n'
prefix='''#include <stdio.h>
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#define BIT(n) (1u<<(n))
#define GENMASK(h,l) (((2u<<(h))-1)&~((1u<<(l))-1))
#define FIELD_GET(mask,v) (((v)&(mask))>>__builtin_ctz(mask))
typedef uint8_t u8;
struct regmap {unsigned int regs[32];int fault,calls;};
static int regmap_read(struct regmap *r,unsigned int reg,unsigned int *value){
 if(++r->calls==r->fault)return -EREMOTEIO;
 *value=r->regs[reg];return 0;
}
static int regmap_write(struct regmap *r,unsigned int reg,unsigned int value){
 if(++r->calls==r->fault)return -EREMOTEIO;
 r->regs[reg]=value;return 0;
}
struct fsa4480 {
 struct regmap *regmap;
 int orientation;
 bool swap_sbu_lanes, configured;
 unsigned long mode;
 unsigned int svid;
 u8 cur_enable;
};
static void usleep_range(int min,int max){assert((min==15 || min==35) && max==1000);}
'''
prefix+=enum(orientation,'TYPEC_ORIENTATION_NONE,').replace('enum typec_orientation','enum typec_orientation')
prefix=prefix.replace(' int orientation;',' enum typec_orientation orientation;')
i=prefix.index('enum typec_orientation {')
e=prefix[i:]
prefix=prefix[:i].replace('struct fsa4480 {',e+'struct fsa4480 {')
prefix+=enum(types,'TYPEC_STATE_SAFE,')+enum(types,'TYPEC_MODE_USB2 =')+enum(dp,'TYPEC_DP_STATE_A =')+enum(dp,'DP_PIN_ASSIGN_A,')
prefix+=dp[dp.index('#define DP_CAP_CAPABILITY'):dp.index('#define DP_CAP_UHBR_13_5_SUPPORT')]
prefix+=new[new.index('#define FSA4480_DEVICE_ID'):new.index('struct fsa4480 {')]
def fn(s):return s[s.index('static int fsa4480_set('):s.index('static int fsa4480_switch_set(')]
prefix+=fn(old).replace('fsa4480_set(', 'previous(')+fn(new)
Path('case.c').write_text(prefix+Path('case-main.txt').read_text())
subprocess.run(['gcc','-O2','-Wall','-Wextra','-Werror','-std=c11','case.c','-o','case'],check=True)
subprocess.run(['./case'],check=True)
