static struct tb371fc_smb1396 c;
static void reset(int r){
 memset(&c,0,sizeof c); c.state=CP_ACTIVE; c.req_vbus_mv=8400;c.switcher_en=true;
 enable=true;raw=r;vbat=4000;temp=250;vbus=8400;contract=TCPM_PSY_PPS_ONLINE;sw=1;
 errprop=errset=errreg=-1;writes=last=reads=ilim=errdac=0;limit=10000000;
}
static void run(void){smb_poll_work(&c.poll_work.work);assert(!c.lock.held);}
static void stopped(void){assert(c.state==CP_COOLDOWN&&!sw&&!writes&&contract==TCPM_PSY_FIXED_ONLINE);}
int main(void){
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
 reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;enable=false;run();assert(!writes&&!sw&&!reads);
 puts("PASS 18 cases; offline only");
 reset(-1000000);vbat=SAFE_VBAT_TAPER_MV;run();stopped();
 assert(c.cooldown_ticks==120);
 for(int t=0;t<5;t++)run();
 assert(c.cooldown_ticks==115);
 errprop=100+POWER_SUPPLY_PROP_CURRENT_NOW;
 run();
 printf("long cooldown ticks after read fault %d\n",c.cooldown_ticks);fflush(stdout);
 assert(c.state==CP_COOLDOWN && c.cooldown_ticks>=114 && !sw && !writes);
 for(int t=0;t<113;t++){run();assert(c.state==CP_COOLDOWN&&!sw&&!writes);}
 run(); assert(!sw&&!writes);
 for(int t=0;t<32;t++){run();assert(!sw&&!writes);}
 for(int e=0;e<2;e++){
  reset(-1000000);vbat=SAFE_VBAT_TAPER_MV;stop_error=e?-ETIMEDOUT:-EAGAIN;run();
  for(int t=0;t<150;t++){assert(c.state==CP_STOPPING&&c.cooldown_ticks==120&&!sw&&!writes);run();}
  stop_error=0;run();stopped();assert(c.cooldown_ticks==120);
 }
 reset(-3000000);errreg=SMB1396_WIN_STATUS_REG;run();stopped();
 assert(c.cooldown_ticks==10);errreg=0;
 for(int t=0;t<9;t++){run();assert(c.state==CP_COOLDOWN&&!writes);}
 run(); assert(c.state==CP_IDLE&&!writes);
 puts("PASS long cooldown, failed fixed-PD return x2, normal cooldown exit");

 for(int tau=2;tau<=8;tau*=2){
  reset(-3000000);window=0;
  int extra=0,peak=c.req_vbus_mv;
  for(int t=0;t<80;t++){
   int old=c.req_vbus_mv;
   raw+=(-6500000-raw)/tau;
   run();
   if(c.req_vbus_mv>old)extra++;
   peak=max(peak,c.req_vbus_mv);
   assert(c.req_vbus_mv<=SAFE_VBUS_MAX_MV&&c.req_vbus_mv<=limit/1000);
  }
  printf("simulated lag=%d observations, rising requests after step=%d, max increase=%d mV\n",tau,extra,peak-8400);
  reset(-3000000);window=DIV2_WIN_OV;run();assert(last<8400);
  reset(-3000000);window=0;ilim=DIV2_IN_ILIM;run();assert(!writes);
 }
 puts("PASS synthetic limit and over-window checks; no physical inference");
}
