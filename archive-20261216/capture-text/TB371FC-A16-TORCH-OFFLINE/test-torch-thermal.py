#!/usr/bin/env python3
"""Extract candidate thermal helper and exercise mocked regmap failure paths."""
from pathlib import Path
import subprocess, tempfile, sys
src=Path(sys.argv[1]).read_text()
a=src.index("static int update_allowed_flash_current(")
b=src.index("static int set_flash_current(",a)
h=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
typedef uint32_t u32;
#define QCOM_MVFLASH_3CH 1
#define QCOM_MVFLASH_4CH 2
#define FLASH_4CH_REVISION_V0P1 1
#define OTST_3CH_MIN_VAL 1
#define OTST1_4CH_V0P1_MIN_VAL 2
#define OTST1_4CH_MIN_VAL 3
#define OTST2_4CH_MIN_VAL 4
#define FLASH_TOTAL_CURRENT_MAX_UA 2000000
#define FLASH_STS_3CH_OTST1 1
#define FLASH_STS_3CH_OTST2 2
#define FLASH_STS_3CH_OTST3 4
#define FLASH_STS_4CH_OTST1 32
#define FLASH_STS_4CH_OTST2 16
#define OTST1_MAX_CURRENT_MA 1000
#define OTST2_MAX_CURRENT_MA 500
#define OTST3_MAX_CURRENT_MA 200
#define min_t(t,a,b) ((t)(a) < (t)(b) ? (t)(a) : (t)(b))
#define dev_dbg(...) ((void)0)
#define mutex_lock(...) ((void)0)
#define mutex_unlock(...) ((void)0)
enum { REG_THERM_THRSH1, REG_THERM_THRSH2, REG_THERM_THRSH3, REG_STATUS2 };
struct qcom_flash_data { int lock, hw_type, revision, r_fields[4]; u32 total_ma; };
struct qcom_flash_led { struct qcom_flash_data *flash_data; u32 current_in_use_ma; };
static unsigned values[4];
static int writes, reads, bad_read, bad_write, failing_restore;
static int regmap_field_read(int f, u32 *v) {
    if (++reads == bad_read) return -ENXIO;
    *v=values[f]; return 0;
}
static int regmap_field_write(int f, u32 v) {
    /* Even an error can follow a bus write that took effect. */
    values[f]=v;
    ++writes;
    if (writes==bad_write) return -EIO;
    if (writes==failing_restore) return -ETIMEDOUT;
    return 0;
}
'''
tail=r'''
static void check(int rd, int wr, int rst, int want_rc, int want_writes, bool strobe) {
    struct qcom_flash_data fd={0,QCOM_MVFLASH_3CH,0,{0,1,2,3},strobe?0:50};
    struct qcom_flash_led led={&fd,strobe?0:50};
    u32 i=300;
    values[0]=6; values[1]=5; values[2]=4; values[3]=FLASH_STS_3CH_OTST3;
    writes=reads=0; bad_read=rd; bad_write=wr; failing_restore=rst;
    assert(update_allowed_flash_current(&led,&i,strobe)==want_rc);
    assert(writes==want_writes);
    assert(values[0]==6 && values[1]==5 && values[2]==4);
    if (want_rc || !strobe) assert(fd.total_ma==0 && i==300 && !led.current_in_use_ma);
    else assert(fd.total_ma==200 && i==200 && led.current_in_use_ma==200);
}
int main(void) {
    check(0,0,0,0,6,true);                 /* nominal 300 -> derated 200 */
    check(1,0,0,-ENXIO,0,true);            /* before any write */
    check(4,0,0,-ENXIO,6,true);            /* status I/O preserves first error */
    check(4,0,4,-ENXIO,6,true);            /* first error survives restore error */
    check(0,1,0,-EIO,4,true);              /* first write may partially apply */
    check(0,2,0,-EIO,5,true);
    check(0,0,4,-ETIMEDOUT,6,true);        /* still restore other thresholds */
    check(0,0,5,-ETIMEDOUT,6,true);
    check(0,0,0,0,0,false);                /* off path reclaims old budget */
    puts("PASS: nine mocked thermal allowance / I/O restoration cases");
}
'''
with tempfile.TemporaryDirectory(prefix="tb371fc-torch-fault-") as tmp:
    c=Path(tmp)/"test.c"; exe=Path(tmp)/"test"
    c.write_text(h+src[a:b]+tail)
    subprocess.run(["cc","-Wall","-Werror",str(c),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
