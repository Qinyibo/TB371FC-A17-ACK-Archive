from pathlib import Path
import shutil, subprocess
src = Path(r'D:\capture\TB371FC-20261216-OpenCode\10-charge\patch_work\tb371fc_smb1396_pps.c.new')
outdir = Path(r'D:\capture\TB371FC-20261216-OpenCode\10-charge\test_work')
old = Path(r'D:\capture\TB371FC-20261215-P0\PPS-Feedback01')
(outdir).mkdir(parents=True, exist_ok=True)
fixture = (old/'fixture.h').read_text()
io = (old/'io.h').read_text()
tests = (old/'tests.c').read_text()
# add a minimal smb_hw_init stub after structs in extracted code via io insertion
io = "static int hw_calls;\nstatic int smb_hw_init(struct tb371fc_smb1396 *c){hw_calls++;return 0;}\n" + io
tests = tests.replace("errprop=errset=errreg=-1;writes=last=reads=ilim=errdac=0;limit=10000000;",
                      "errprop=errset=errreg=-1;writes=last=reads=ilim=errdac=0;limit=10000000;hw_calls=0;")
tests = tests.replace("reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;enable=false;run();assert(!writes&&!sw&&!reads);",
                      "reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;enable=false;run();assert(!writes&&!sw&&!reads&&hw_calls==0);\n"
                      " reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;run();assert(hw_calls==1);\n"
                      " reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;enable=false;run();assert(hw_calls==0);")
tests = tests.replace("PASS 18 cases; offline only", "PASS 21 cases (incl disabled no-write/lazy-init); offline only")
s = src.read_text()
def cut(a,b): return s[s.index(a):s.index(b, s.index(a))]
code = fixture + cut('#define DRV_NAME','static struct i2c_client *g_auto_client') + io + cut('static int smb_confirm_switcher_off','static enum power_supply_property smb1396_psy_props') + tests
(outdir/'candidate-test.c').write_text(code)
print('wrote', outdir/'candidate-test.c', len(code))
