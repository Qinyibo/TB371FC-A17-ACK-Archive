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
struct qcom_flash_data { int lock, hw_type, revision, r_fields[4]; u32 total_ma; bool torch_fault_latched; };
struct qcom_flash_led { struct qcom_flash_data *flash_data; u32 current_in_use_ma; u32 max_torch_current_ma; };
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
a2=src.index("static int qcom_flash_force_torch_off(")
b2=src.index("static const struct led_flash_ops",a2)
stub=r"""
enum led_brightness { LED_OFF=0, LED_FULL=255 };
enum { SW_STROBE, TORCH_MODE };
struct led_classdev { unsigned status; };
struct led_classdev_flash { struct qcom_flash_led *led; };
static struct led_classdev_flash fake_device;
static int off_chan_calls, off_module_calls, fail_enable, fail_off, programmed;
static struct led_classdev_flash *lcdev_to_flcdev(struct led_classdev *dev) { (void)dev; return &fake_device; }
static struct qcom_flash_led *flcdev_to_qcom_fled(struct led_classdev_flash *dev) {return dev->led;}
static int set_flash_strobe(struct qcom_flash_led *led, int x, bool on) {
    (void)led; (void)x; if(!on) off_chan_calls++;
    return on && fail_enable==4 ? -EIO : !on && fail_off==1 ? -EIO : 0;
}
static int set_flash_module_en(struct qcom_flash_led *led, bool on) {
    (void)led; if(!on) off_module_calls++;
    return on && fail_enable==3 ? -EIO : !on && fail_off==2 ? -EIO : 0;
}
static int set_flash_current(struct qcom_flash_led *led, u32 current_ma, int x) {
    (void)led; (void)x; programmed=current_ma; return fail_enable==1 ? -EIO : 0;
}
static int set_flash_timeout(struct qcom_flash_led *led, unsigned x) {
    (void)led; (void)x; return fail_enable==2 ? -EIO : 0;
}
"""
tail=r'''
static void check(int rd, int wr, int rst, int want_rc, int want_writes, bool strobe) {
    struct qcom_flash_data fd={0,QCOM_MVFLASH_3CH,0,{0,1,2,3},strobe?0:50,false};
    struct qcom_flash_led led={&fd,strobe?0:50,50};
    u32 i=300;
    values[0]=6; values[1]=5; values[2]=4; values[3]=FLASH_STS_3CH_OTST3;
    writes=reads=0; bad_read=rd; bad_write=wr; failing_restore=rst;
    assert(update_allowed_flash_current(&led,&i,strobe)==want_rc);
    assert(writes==want_writes);
    assert(values[0]==6 && values[1]==5 && values[2]==4);
    if (want_rc || !strobe) assert(fd.total_ma==0 && i==300 && !led.current_in_use_ma);
    else assert(fd.total_ma==200 && i==200 && led.current_in_use_ma==200);
}
static void check_enable(int fe, int fo, int expected, int clears) {
    struct qcom_flash_data data={0,QCOM_MVFLASH_3CH,0,{0,1,2,3},0,false};
    struct qcom_flash_led led={&data,0,50};
    struct led_classdev dev={0};
    fake_device.led=&led;
    values[0]=6; values[1]=5; values[2]=4; values[3]=0;
    writes=reads=bad_read=bad_write=failing_restore=0;
    off_chan_calls=off_module_calls=programmed=0; fail_enable=fe; fail_off=fo;
    assert(qcom_flash_led_brightness_set(&dev, LED_FULL)==expected);
    assert(off_chan_calls==clears && off_module_calls==clears);
    assert(data.torch_fault_latched==(fo!=0));
    assert(programmed==(fo ? 0 : 50));
    if(expected) assert(!data.total_ma && !led.current_in_use_ma);
}
static void check_latch(void) {
    struct qcom_flash_data data={0,QCOM_MVFLASH_3CH,0,{0,1,2,3},0,false};
    struct qcom_flash_led led={&data,0,50};
    u32 i=50;
    values[0]=6; values[1]=5; values[2]=4; values[3]=0;
    writes=reads=bad_read=bad_write=0; failing_restore=4;
    assert(update_allowed_flash_current(&led,&i,true)==-ETIMEDOUT);
    assert(data.torch_fault_latched && writes==6);
    failing_restore=0;
    assert(update_allowed_flash_current(&led,&i,true)==-EIO && writes==6);
    assert(update_allowed_flash_current(&led,&i,false)==0 && writes==6);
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
    check_latch();
    check_enable(0,0,0,1);
    check_enable(1,0,-EIO,2);
    check_enable(2,0,-EIO,2);
    check_enable(3,0,-EIO,2);
    check_enable(4,0,-EIO,2);
    check_enable(0,1,-EIO,1);
    check_enable(0,2,-EIO,1);
    puts("PASS: 17 thermal, fault-latch and torch rollback cases");
}
'''
with tempfile.TemporaryDirectory(prefix="tb371fc-torch-fault-") as tmp:
    c=Path(tmp)/"test.c"; exe=Path(tmp)/"test"
    c.write_text(h+src[a:b]+stub+src[a2:b2]+tail)
    subprocess.run(["cc","-Wall","-Werror",str(c),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
