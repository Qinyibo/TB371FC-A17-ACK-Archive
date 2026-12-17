static struct tb371fc_smb1396 c;
static void reset(int r){
 memset(&c,0,sizeof c); c.state=CP_ACTIVE; c.hw_state=SMB_HW_READY; c.req_vbus_mv=8400;c.switcher_en=true;
 enable=true;raw=r;vbat=4000;temp=250;vbus=8400;contract=TCPM_PSY_PPS_ONLINE;sw=1;
 errprop=errset=errreg=-1;writes=last=reads=ilim=errdac=updates=0;limit=10000000;
 cancel_calls=msleep_calls=wup_unreg_calls=0;lock_held=0;enable_lock.held=0;
}
static void run(void){smb_poll_work(&c.poll_work.work);assert(!c.lock.held && !lock_held);}
static void stopped(void){assert(c.state==CP_COOLDOWN&&!sw&&!writes&&contract==TCPM_PSY_FIXED_ONLINE);}
int main(void){
 (void)i2c_bus;
 assert(enable==ORIG);
 reset(-6500000);run();
 printf("original=%d high current feedback=%d command_delta=%d\n",ORIG,c.last_ibat_ma,last-8400);
 if(ORIG){assert(last>8400);return 0;}
 assert(last<8400&&c.last_ibat_ma==6500);
 reset(-5800000);run();assert(!writes&&c.last_ibat_ma==5800);
 reset(-1000000);vbat=SAFE_VBAT_TAPER_MV;run();stopped();
 reset(-3000000);vbat=SAFE_VBAT_TAPER_MV;run();assert(sw&&last<8400);
 reset(800000);run();stopped();assert(c.last_ibat_ma==-800);
 reset(0);run();stopped();
 reset(-3000000);ilim=DIV2_IN_ILIM;run();assert(!writes);
 reset(-3000000);errprop=100+POWER_SUPPLY_PROP_CURRENT_NOW;run();stopped();
 reset(-3000000);errprop=200+POWER_SUPPLY_PROP_VOLTAGE_NOW;run();stopped();
 reset(-3000000);errreg=SMB1396_WIN_STATUS_REG;run();stopped();
 reset(-3000000);errreg=SMB1396_ILIM_STATUS_REG;run();stopped();
 reset(-3000000);temp=SAFE_TEMP_CUTOFF_DECI_C;run();stopped();
 reset(-3000000);limit=8100000;run();stopped();
 reset(-3000000);errset=POWER_SUPPLY_PROP_VOLTAGE_NOW;run();stopped();
 reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;errset=POWER_SUPPLY_PROP_CURRENT_NOW;run();stopped();
 reset(-3000000);c.state=CP_STARTING;sw=0;vbus=0;run();stopped();
 reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;errdac=-EIO;run();assert(!sw&&contract==1&&c.state==CP_COOLDOWN);

 /* v2: disabled idle never touches hardware */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=0;contract=1;enable=false;reads=updates=0;
 run();assert(!writes&&!sw&&reads==0&&updates==0&&c.hw_state==SMB_HW_UNINIT);

 /* v2: disabled active path still runs safe stop confirmation */
 reset(-3000000);c.state=CP_ACTIVE;c.hw_state=SMB_HW_READY;sw=1;contract=TCPM_PSY_PPS_ONLINE;enable=false;
 run();assert(!sw&&contract==TCPM_PSY_FIXED_ONLINE&&c.state==CP_IDLE);

 /* v2: lazy init success through real wrapper */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=0;contract=TCPM_PSY_FIXED_ONLINE;reads=updates=0;errdac=0;
 run();assert(c.hw_state==SMB_HW_READY&&reads>=3&&updates>=9&&!sw);

 /* v2: init failure marks INIT_FAILED, attempts rollback, does not start CP */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=1;c.switcher_en=true;contract=TCPM_PSY_FIXED_ONLINE;errdac=-EIO;reads=updates=0;
 run();assert(c.hw_state==SMB_HW_INIT_FAILED&&!sw&&c.state==CP_IDLE&&reads>=5&&updates>=10);
 int fail_r=reads,fail_u=updates;
 /* v2: INIT_FAILED is latched while enable stays true (no poll-loop retry) */
 run();assert(c.hw_state==SMB_HW_INIT_FAILED&&reads==fail_r&&updates==fail_u);
 /* v2: a disabled poll re-arms one retry on next enable */
 enable=false;run();assert(c.hw_state==SMB_HW_INIT_FAILED&&reads==fail_r&&updates==fail_u);
 enable=true;run();assert(c.hw_state==SMB_HW_INIT_FAILED&&reads>fail_r&&updates>fail_u);
 fail_r=reads;fail_u=updates;
 run();assert(reads==fail_r&&updates==fail_u);

 /* v2: remove after INIT_FAILED still stops/confirms, cancel before lock */
 int r0=reads,u0=updates;
 tb371fc_smb1396_remove((struct i2c_client *)&c);
 assert(cancel_calls==1&&msleep_calls==0&&reads>r0&&updates>u0&&!c.lock.held);

 /* v2: remove after UNINIT skips all hardware access */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=0;contract=TCPM_PSY_FIXED_ONLINE;reads=updates=0;
 tb371fc_smb1396_remove((struct i2c_client *)&c);
 assert(cancel_calls==1&&msleep_calls==0&&reads==0&&updates==0&&c.state==CP_IDLE);

 /* v2: rollback read failure still marks INIT_FAILED and teardown retries 3x */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=1;c.switcher_en=true;errdac=-EIO;errreg=SMB1396_MISC_SL_SWITCH_EN_REG;reads=updates=0;
 int rc=smb_hw_init(&c);
 assert(rc==-EIO&&c.hw_state==SMB_HW_INIT_FAILED);
 r0=reads;u0=updates;
 tb371fc_smb1396_remove((struct i2c_client *)&c);
 assert(cancel_calls==1&&msleep_calls==2&&reads>r0&&updates>u0&&c.state==CP_STOPPING);

 puts("PASS 25 cases (incl v2 tri-state rollback/teardown/disabled); offline only");
}
