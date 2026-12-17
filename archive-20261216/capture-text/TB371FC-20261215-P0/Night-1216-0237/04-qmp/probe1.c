#include <assert.h>
#include <stdio.h>
#include <stdbool.h>
struct qmp_combo{unsigned init_count;};
static int step,fail_at;
static int inject(void){return ++step==fail_at ? -5 : 0;}
#define regulator_bulk_enable(...) inject()
#define reset_control_bulk_assert(...) inject()
#define reset_control_bulk_deassert(...) inject()
#define clk_bulk_prepare_enable(...) inject()
#define regulator_bulk_disable(...) ((void)0)
#define dev_err(...) ((void)0)
static int check(struct qmp_combo *qmp,bool force){int ret;
if (!force && qmp->init_count++)
		return 0;

	ret = regulator_bulk_enable(cfg->num_vregs, qmp->vregs);
	if (ret) {
		dev_err(qmp->dev, "failed to enable regulators, err=%d\n", ret);
		goto err_decrement_count;
	}

	ret = reset_control_bulk_assert(cfg->num_resets, qmp->resets);
	if (ret) {
		dev_err(qmp->dev, "reset assert failed\n");
		goto err_disable_regulators;
	}

	ret = reset_control_bulk_deassert(cfg->num_resets, qmp->resets);
	if (ret) {
		dev_err(qmp->dev, "reset deassert failed\n");
		goto err_disable_regulators;
	}

	ret = clk_bulk_prepare_enable(qmp->num_clks, qmp->clks);
	if (ret)
		goto err_assert_reset;

	return 0;
err_assert_reset:
	reset_control_bulk_assert(cfg->num_resets, qmp->resets);
err_disable_regulators:
	regulator_bulk_disable(cfg->num_vregs, qmp->vregs);
err_decrement_count:
	if (!force)
		qmp->init_count--;

	return ret;
}


int main(void){
unsigned tests=0,errors=0;
for(unsigned n=0;n<3;n++)for(int f=0;f<=1;f++)for(int failure=0; failure<=4;failure++){
 if(f && !n)continue;
 step=0;fail_at=failure;
 struct qmp_combo q={n};int r=check(&q,f);
 int error=failure&&(f||!n);
 assert(r==(error?-5:0));if(q.init_count!=n+(!f&&!error))errors++;
 tests++;
}
printf("resource/owner cases=%u wrong counts=%u\n",tests,errors);assert(errors==EXPECTED);
}
