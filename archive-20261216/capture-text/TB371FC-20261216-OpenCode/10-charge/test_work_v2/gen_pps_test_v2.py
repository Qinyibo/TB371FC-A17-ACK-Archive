from pathlib import Path
src = Path('/mnt/d/capture/TB371FC-20261216-OpenCode/10-charge/tb371fc_smb1396_pps.c.v2')
outdir = Path('/mnt/d/capture/TB371FC-20261216-OpenCode/10-charge/test_work_v2')
old = Path('/mnt/d/capture/TB371FC-20261215-P0/PPS-Feedback01')
outdir.mkdir(parents=True, exist_ok=True)
fixture = (old/'fixture.h').read_text()
io_old = (old/'io.h').read_text()
tests = (outdir/'tests_v2_template.c').read_text()

fixture = fixture.replace(
    "#define mutex_lock(m) assert(!(m)->held++)\n#define mutex_unlock(m) assert(!--(m)->held)",
    "static int lock_held;\n"
    "#define DEFINE_MUTEX(x) struct mutex x\n"
    "#define mutex_lock(m) do { assert(!(m)->held); (m)->held=1; lock_held++; } while(0)\n"
    "#define mutex_unlock(m) do { assert((m)->held); (m)->held=0; assert(lock_held>0); lock_held--; } while(0)")
for macro in ('dev_info', 'dev_err', 'dev_warn', 'dev_warn_ratelimited', 'dev_err_ratelimited'):
    fixture = fixture.replace(f"#define {macro}(...)",
        f"#define {macro}(dev, ...) do {{ if (0) fprintf(stderr, __VA_ARGS__); (void)(dev); }} while(0)")

io = r'''
struct device { int dummy; };
struct i2c_client { struct device dev; };
static int updates, cancel_calls, msleep_calls, wup_unreg_calls;
enum {POWER_SUPPLY_PROP_ONLINE,POWER_SUPPLY_PROP_USB_TYPE,POWER_SUPPLY_PROP_VOLTAGE_NOW,POWER_SUPPLY_PROP_CURRENT_NOW,POWER_SUPPLY_PROP_TEMP,POWER_SUPPLY_PROP_VOLTAGE_MAX,POWER_SUPPLY_PROP_CURRENT_MAX,POWER_SUPPLY_USB_TYPE_PD,POWER_SUPPLY_USB_TYPE_PD_PPS};
static struct power_supply tcp={0},bat={1},usb={2};
static int raw,vbat,temp,vbus,contract,errprop,errset,errreg,sw,reads,writes,last,ilim,limit,errdac;
static struct power_supply *find_tcpm_psy(void){return &tcp;}
static struct power_supply *power_supply_get_by_name(const char *s){return strcmp(s,"mm8013")?&usb:&bat;}
#define power_supply_put(p) ((void)(p))
#define i2c_get_clientdata(c) ((struct tb371fc_smb1396 *)(c))
static void cancel_delayed_work_sync(struct delayed_work *d){assert(!lock_held);cancel_calls++;}
static void msleep(unsigned int ms){msleep_calls++;}
static void wakeup_source_unregister(void *ws){wup_unreg_calls++;}
static int psy_get_int(struct power_supply *p,int prop,int *out){
 if(prop+100*p->index==errprop)return -EIO;
 switch(prop){
 case POWER_SUPPLY_PROP_ONLINE:*out=contract;break;
 case POWER_SUPPLY_PROP_USB_TYPE:*out=POWER_SUPPLY_USB_TYPE_PD_PPS;break;
 case POWER_SUPPLY_PROP_CURRENT_NOW:*out=raw;break;
 case POWER_SUPPLY_PROP_VOLTAGE_NOW:*out=(p==&bat?vbat:vbus)*1000;break;
 case POWER_SUPPLY_PROP_VOLTAGE_MAX:*out=limit;break;
 case POWER_SUPPLY_PROP_CURRENT_MAX:*out=3000000;break;
 case POWER_SUPPLY_PROP_TEMP:*out=temp;break;
 default:abort();}
 return 0;
}
static int psy_set_int(struct power_supply *p,int prop,int v){
 if(prop==errset)return -EIO;
 if(prop==POWER_SUPPLY_PROP_ONLINE)contract=v;
 if(prop==POWER_SUPPLY_PROP_VOLTAGE_NOW){writes++;last=v/1000;}
 return 0;
}
static int smb_read(struct tb371fc_smb1396 *c,int reg,u8 *out){
 reads++;if(reg==errreg)return -EIO;
 if(reg==SMB1396_REVID_TYPE_REG)*out=0x51;
 else if(reg==SMB1396_REVID_SUBTYPE_REG)*out=0x35;
 else if(reg==SMB1396_PERPH0_SUBTYPE_REG)*out=0x79;
 else if(reg==SMB1396_MISC_SL_SWITCH_EN_REG)*out=sw?EN_SWITCHER:0;
 else if(reg==SMB1396_ILIM_STATUS_REG)*out=ilim;
 else *out=0;
 return 0;
}
static int smb_update(struct tb371fc_smb1396 *c,int reg,int mask,int v){
 updates++;
 if(reg==SMB1396_MISC_SL_SWITCH_EN_REG)sw=(v&mask)?1:0;
 return 0;
}
static int smb_set_iin_ma(struct tb371fc_smb1396 *c,int v){return errdac;}
static int smb_set_switcher(struct tb371fc_smb1396 *c,bool on){sw=on;c->switcher_en=on;return 0;}
'''

s = src.read_text()

def cut(a, b):
    return s[s.index(a):s.index(b, s.index(a))]

head = cut('#define DRV_NAME', 'static struct i2c_client *g_auto_client')
initf = cut('static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode);',
            'static struct power_supply *find_tcpm_psy(void)')
mid = cut('static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode)\n{',
          'static enum power_supply_property smb1396_psy_props')
removef = cut('static void tb371fc_smb1396_remove(struct i2c_client *client)',
              'static void tb371fc_smb1396_shutdown(struct i2c_client *client)')
code = fixture + head + io + initf + mid + removef + tests
(outdir/'candidate-test-v2.c').write_text(code)
print('wrote', outdir/'candidate-test-v2.c', len(code))
