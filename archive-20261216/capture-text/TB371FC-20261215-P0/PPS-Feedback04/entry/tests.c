static struct tb371fc_smb1396 c;
static void reset(int r){
 memset(&c,0,sizeof c); c.state=CP_ACTIVE; c.req_vbus_mv=8400;c.switcher_en=true;
 enable=true;raw=r;vbat=4000;temp=250;vbus=8400;contract=TCPM_PSY_PPS_ONLINE;sw=1;
 errprop=errset=errreg=-1;writes=last=reads=ilim=errdac=0;limit=10000000;
}
static void run(void){smb_poll_work(&c.poll_work.work);assert(!c.lock.held);}
static const char *states[]={"IDLE","STARTING","ACTIVE","STOPPING","COOLDOWN"};
static void step(const char *scenario,int tick){
 int old=c.req_vbus_mv;
 run();
 printf("%s,%d,%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
 scenario,tick,states[c.state],c.cooldown_ticks,c.req_vbus_mv,raw,vbat,!!(window&DIV2_WIN_OV),!!(window&DIV2_WIN_UV),!!ilim,starts,contract,temp,stop_error,c.req_vbus_mv-old);
}
static void init(int phase,int limited,int over){
 reset(-3000000);starts=0;window=over ? DIV2_WIN_OV : 0;ilim=limited?DIV2_IN_ILIM:0;
 c.state=phase;c.req_vbus_mv=phase==CP_IDLE?0:8400;sw=0;c.switcher_en=false;
 contract=phase==CP_IDLE ? TCPM_PSY_FIXED_ONLINE : TCPM_PSY_PPS_ONLINE;
}
int main(void) {
 if(ORIG)return 0;
 puts("scenario,tick,state,cooldown_ticks,req_mV,synthetic_raw_uA,vbat_mV,ov,uv,ilim,start_count,online,temp_deciC,stop_error,delta_req_mV");
 for(int mode=0;mode<4;mode++){
  for(int phase=CP_IDLE;phase<=CP_STARTING;phase++){
   init(phase,mode&1,mode&2);
   for(int t=0;t<2;t++)step(phase==CP_IDLE?"idle":"starting",t);
   if(!mode)assert(c.state==CP_ACTIVE&&starts==1);else assert(!sw&&!starts&&!writes);
  }
 }
 for(int u=1;u<=3;u+=2){
  for(int e=0;e<2;e++){
   reset(-1000000);starts=0;window=0;vbat=SAFE_VBAT_TAPER_MV;
   c.req_vbus_mv=9800;stop_error=e?-ETIMEDOUT:-EAGAIN;
   const char* name=u==1?(e?"short_timeout":"short_again"):(e?"long_timeout":"long_again");
   for(int t=0;t<135;t++){
    if(t==5)contract=TCPM_PSY_OFFLINE;
    if(t==5+u){contract=TCPM_PSY_FIXED_ONLINE;temp=250;vbat=4000;stop_error=0;}
    step(name,t);
    if(t<5)assert(c.state==CP_STOPPING&&!sw&&!starts);
    if(t==5)assert(!c.req_vbus_mv&&!c.req_ibus_ma);
    if(t>=5)assert(c.req_vbus_mv!=9800);
    if(t>=5&&t<=125)assert(!sw&&!starts&&!writes);
    if(t==127)assert(starts==1);
   }
  }
 }
 for(int mode=0;mode<3;mode++){
  reset(-2500000);starts=0;window=mode==1?DIV2_WIN_OV:0;ilim=DIV2_IN_ILIM;
  c.req_vbus_mv=SAFE_VBUS_MIN_MV-PPS_STEP_MV;
  if(mode==2)vbat=SAFE_VBAT_TAPER_MV;
  step("invalid_cached_low",mode);assert(!sw&&!starts&&!writes);
 }
 return 0;
}
