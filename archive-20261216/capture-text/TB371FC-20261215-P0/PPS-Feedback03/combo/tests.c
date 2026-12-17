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
int main(void) {
 assert(enable==ORIG); if(ORIG)return 0;
 puts("scenario,tick,state,cooldown_ticks,req_mV,synthetic_raw_uA,vbat_mV,ov,uv,ilim,start_count,online,temp_deciC,stop_error,delta_req_mV");
 for (int mode=0;mode<4;mode++){
  reset(-3000000);window=starts=0;
  const char *name[]={"taper_ilim","ilim_only","uv_ilim","ov_ilim"};
  for (int i=0;i<14;i++){
   int old=c.req_vbus_mv;
   raw+=(-6500000-raw)/8;
   if (i>=2){
    ilim=DIV2_IN_ILIM;
    if(mode==0)vbat=SAFE_VBAT_TAPER_MV+1;
    if(mode==2)window=DIV2_WIN_UV;
    if(mode==3)window=DIV2_WIN_OV;
   }
   step(name[mode],i);
   if(i>=2)assert(c.req_vbus_mv<=old);
   assert(c.state==CP_ACTIVE && !starts);
  }
 }
 for(int e=0;e<2;e++)for(int u=0;u<2;u++){
  reset(-1000000);window=starts=0;vbat=SAFE_VBAT_TAPER_MV;
  stop_error=e?-ETIMEDOUT:-EAGAIN;
  const char *name=e?(u?"timeout_unplug":"timeout_hot"):(u?"again_unplug":"again_hot");
  for(int i=0;i<150;i++){
   if (i==5) { if(u) contract=TCPM_PSY_OFFLINE; else temp=SAFE_TEMP_CUTOFF_DECI_C; }
   if(i==6 && u){contract=TCPM_PSY_FIXED_ONLINE;vbat=4000;temp=SAFE_TEMP_CUTOFF_DECI_C;}
   if(i==22)stop_error=0;
   step(name,i);
   assert(!starts&&!writes&&!sw);
   if (i<(u?5:22))assert(c.state==CP_STOPPING&&c.cooldown_ticks==120);
   else assert(!c.req_vbus_mv&&!c.req_ibus_ma);
  }
 }
 return 0;
}
