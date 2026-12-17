enum {POWER_SUPPLY_PROP_ONLINE,POWER_SUPPLY_PROP_USB_TYPE,POWER_SUPPLY_PROP_VOLTAGE_NOW,POWER_SUPPLY_PROP_CURRENT_NOW,POWER_SUPPLY_PROP_TEMP,POWER_SUPPLY_PROP_VOLTAGE_MAX,POWER_SUPPLY_PROP_CURRENT_MAX,POWER_SUPPLY_USB_TYPE_PD,POWER_SUPPLY_USB_TYPE_PD_PPS};
static struct power_supply tcp={0},bat={1},usb={2};
static int stop_error,window,starts;
static int raw,vbat,temp,vbus,contract,errprop,errset,errreg,sw,reads,writes,last,ilim,limit,errdac;
static struct power_supply *find_tcpm_psy(void){return &tcp;}
static struct power_supply *power_supply_get_by_name(const char *s){return strcmp(s,"mm8013")?&usb:&bat;}
#define power_supply_put(p) ((void)(p))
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
 if(prop==POWER_SUPPLY_PROP_ONLINE && v==TCPM_PSY_FIXED_ONLINE && stop_error)return stop_error;
 if(prop==errset)return -EIO;
 if(prop==POWER_SUPPLY_PROP_ONLINE)contract=v;
 if(prop==POWER_SUPPLY_PROP_VOLTAGE_NOW){writes++;last=v/1000;}
 return 0;
}
static int smb_read(struct tb371fc_smb1396 *c,int reg,u8 *out){
 reads++;if(reg==errreg)return -EIO;
 *out=(reg==SMB1396_ILIM_STATUS_REG)?ilim:(reg==SMB1396_WIN_STATUS_REG?window:0);return 0;
}
static int smb_update(struct tb371fc_smb1396 *c,int reg,int mask,int v){sw=v;return 0;}
static int smb_set_iin_ma(struct tb371fc_smb1396 *c,int v){return errdac;}
static int smb_set_switcher(struct tb371fc_smb1396 *c,bool on){if(on)starts++;sw=on;c->switcher_en=on;return 0;}
