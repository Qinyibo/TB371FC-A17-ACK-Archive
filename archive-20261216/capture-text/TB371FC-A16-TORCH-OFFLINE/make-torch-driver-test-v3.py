from pathlib import Path
import sys
d=Path(sys.argv[1]); p=d/"test-torch-thermal.py"; s=p.read_text()
s=s.replace("u32 total_ma; };","u32 total_ma; bool torch_fault_latched; };").replace("{0,QCOM_MVFLASH_3CH,0,{0,1,2,3},strobe?0:50}","{0,QCOM_MVFLASH_3CH,0,{0,1,2,3},strobe?0:50,false}")
s=s.replace("struct qcom_flash_led { struct qcom_flash_data *flash_data; u32 current_in_use_ma; };","struct qcom_flash_led { struct qcom_flash_data *flash_data; u32 current_in_use_ma; u32 max_torch_current_ma; };").replace("led={&fd,strobe?0:50};","led={&fd,strobe?0:50,50};")
pos=s.index("tail=r")
inject=r'''a2=src.index("static int qcom_flash_force_torch_off(")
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
'''
s=s[:pos]+inject+s[pos:]
s=s.replace("int main(void) {",r"""static void check_enable(int fe, int fo, int expected, int clears) {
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
int main(void) {""")
s=s.replace('    puts("PASS: nine mocked thermal allowance / I/O restoration cases");',r"""    check_latch();
    check_enable(0,0,0,1);
    check_enable(1,0,-EIO,2);
    check_enable(2,0,-EIO,2);
    check_enable(3,0,-EIO,2);
    check_enable(4,0,-EIO,2);
    check_enable(0,1,-EIO,1);
    check_enable(0,2,-EIO,1);
    puts("PASS: 17 thermal, fault-latch and torch rollback cases");""")
s=s.replace("c.write_text(h+src[a:b]+tail)","c.write_text(h+src[a:b]+stub+src[a2:b2]+tail)")
(d/"test-torch-driver-v3.py").write_text(s)
