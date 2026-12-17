from pathlib import Path
import subprocess as sp
for base in ['original','new']:
 s=Path(base+'.c').read_text()
 def cut(a,b):return s[s.index(a):s.index(b,s.index(a))]
 code=Path("fixture.h").read_text()+cut('#define DRV_NAME','static struct i2c_client *g_auto_client')+Path("io.h").read_text()+cut('static int smb_confirm_switcher_off','static enum power_supply_property smb1396_psy_props')+Path("tests.c").read_text()
 Path(base+'-test.c').write_text(code)
 sp.run(['clang','-std=c11','-Wall','-Werror','-Wno-unused-variable','-Wno-unused-but-set-variable','-fsanitize=undefined','-fno-sanitize-recover=all','-DORIG='+str(int(base=='original')),base+'-test.c','-o',base+'-test'],check=True)
 sp.run(['./'+base+'-test'],check=True)
