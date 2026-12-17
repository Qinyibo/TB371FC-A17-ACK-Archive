from pathlib import Path
import subprocess, sys, tempfile
s=Path(sys.argv[1]).read_text()
a=s.index('static bool tcpm_fixed_5v_rdo_ok(')
b=s.index('\n}',a)+2
preamble=r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
typedef uint32_t u32;
enum { PDO_TYPE_FIXED=0 };
static unsigned rdo_index(u32 r) { return (r>>28)&7; }
static unsigned rdo_op_current(u32 r) { return ((r>>10)&1023)*10; }
static unsigned rdo_max_current(u32 r) { return (r&1023)*10; }
static unsigned pdo_type(u32 p) { return p>>30; }
static unsigned pdo_fixed_voltage(u32 p) { return ((p>>10)&1023)*50; }
#define RDO(i,o,m) (((i)<<28)|((o)/10<<10)|((m)/10))
#define FIX(v) ((v)/50<<10)
'''
cases=r'''
int main(void){
  u32 caps[]={FIX(5000), FIX(9000), 3U<<30 | FIX(5000), FIX(12000)};
  assert(tcpm_fixed_5v_rdo_ok(caps,4,RDO(1,500,500)));
  assert(tcpm_fixed_5v_rdo_ok(caps,4,RDO(1,100,100)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(1,510,500)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(1,500,510)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(2,500,500)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(3,500,500)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(4,500,500)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(0,500,500)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,4,RDO(5,500,500)));
  assert(!tcpm_fixed_5v_rdo_ok(caps,0,RDO(1,500,500)));
}
'''
with tempfile.TemporaryDirectory() as d:
 d=Path(d); src=d/'rdo.c'; out=d/'rdo'
 src.write_text(preamble+s[a:b]+cases)
 subprocess.run(['cc','-Wall','-Wextra','-Werror',str(src),'-o',str(out)],check=True)
 subprocess.run([str(out)],check=True)
print('RDO guard: 10/10 production-helper cases passed')
