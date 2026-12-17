#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
typedef uint8_t u8;
struct mutex {int held;}; struct work_struct {int event;}; struct delayed_work {struct work_struct work;};
struct power_supply {int index;};
#define BIT(i) (1u<<(i))
#define GENMASK(h,l) ((~0UL<<(l)) & (~0UL>>(63-(h))))
#define module_param(...)
#define MODULE_PARM_DESC(...)
#define container_of(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#define clamp(a,b,c) min(max((a),(b)),(c))
#define mutex_lock(m) assert(!(m)->held++)
#define mutex_unlock(m) assert(!--(m)->held)
#define dev_info(...)
#define dev_err(...)
#define dev_warn(...)
#define dev_warn_ratelimited(...)
#define dev_err_ratelimited(...)
#define power_supply_changed(...)
#define __pm_stay_awake(...)
#define __pm_relax(...)
#define schedule_delayed_work(...)
