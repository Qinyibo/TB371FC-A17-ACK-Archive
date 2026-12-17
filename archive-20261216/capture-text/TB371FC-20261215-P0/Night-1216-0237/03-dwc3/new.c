#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
struct dwc3 {int reset_rc, start_rc, run_rc,setup,start,run;};
static int dwc3_core_soft_reset(struct dwc3 *p){return p->reset_rc;}
static int dwc3_event_buffers_setup(struct dwc3 *p){p->setup++;return 0;}
static int __dwc3_gadget_start(struct dwc3 *p){p->start++;return p->start_rc;}
static int dwc3_gadget_run_stop(struct dwc3 *p,bool on){assert(on);p->run++;return p->run_rc;}
static int dwc3_gadget_soft_connect(struct dwc3 *dwc)
{
	int ret;

	/*
	 * In the Synopsys DWC_usb31 1.90a programming guide section
	 * 4.1.9, it specifies that for a reconnect after a
	 * device-initiated disconnect requires a core soft reset
	 * (DCTL.CSftRst) before enabling the run/stop bit.
	 */
	ret = dwc3_core_soft_reset(dwc);
	if (ret)
		return ret;

	dwc3_event_buffers_setup(dwc);

	ret = __dwc3_gadget_start(dwc);
	if (ret)
		return ret;

	return dwc3_gadget_run_stop(dwc, true);
}


int main(void) {
 int errors[]={0,-5,-16,-22,-110};
 int cases=0,bad=0;
 for (int i=0;i<5;i++)for (int j=0;j<5;j++)for (int k=0;k<5;k++){
   struct dwc3 d={.reset_rc=errors[i],.start_rc=errors[j],.run_rc=errors[k]};
   int r=dwc3_gadget_soft_connect(&d);
   assert(d.setup==!i && d.start==!i);
   if(!i && j) {
    if(d.run) bad++;
    assert(OLD ? (d.run==1 && r==errors[k]) : (d.run==0 && r==errors[j]));
   }else assert(i?(d.run==0 && r==errors[i]):(d.run==1 && r==errors[k]));
   cases++;
 }
 assert(bad==(OLD?20:0));
 printf("old=%d combinations=%d continued_after_start_failure=%d\n",OLD,cases,bad);
}
