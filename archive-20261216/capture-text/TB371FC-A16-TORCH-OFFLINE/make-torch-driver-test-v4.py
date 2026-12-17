from pathlib import Path
import sys
d=Path(sys.argv[1]); s=(d/"test-torch-driver-v3.py").read_text()
s=s.replace('a2=src.index("static int qcom_flash_force_torch_off(")','a2=src.index("static int qcom_flash_check_torch_command(")')
s=s.replace("#define min_t", "#define BIT(n) (1U<<(n))\n#define min_t")
s=s.replace("REG_THERM_THRSH3, REG_STATUS2 };","REG_THERM_THRSH3, REG_STATUS2, REG_CHAN_EN, REG_MODULE_EN };")
s=s.replace("r_fields[4]","r_fields[6]").replace("values[4]","values[6]")
s=s.replace("u32 max_torch_current_ma; };","u32 max_torch_current_ma; unsigned char chan_count, *chan_id; };")
s=s.replace("{0,1,2,3}","{0,1,2,3,4,5}")
s=s.replace("struct qcom_flash_led led={&fd,strobe?0:50,50};","struct qcom_flash_led led={&fd,strobe?0:50,50,0,NULL};")
s=s.replace("struct qcom_flash_led led={&data,0,50};","unsigned char id=0;\n    struct qcom_flash_led led={&data,0,50,1,&id};")
s=s.replace("fail_enable, fail_off, programmed;","fail_enable, fail_off, programmed, mismatch;")
s=s.replace("if(!on) off_chan_calls++;\n    return on", """if(!on) off_chan_calls++;
    if(on && mismatch!=3) values[REG_CHAN_EN]|=1;
    if(!on && mismatch!=1) values[REG_CHAN_EN]&=~1;
    return on""")
s=s.replace("if(!on) off_module_calls++;\n    return on", """if(!on) off_module_calls++;
    if(on && mismatch!=4) values[REG_MODULE_EN]=1;
    if(!on && mismatch!=2 && !values[REG_CHAN_EN]) values[REG_MODULE_EN]=0;
    return on""")
s=s.replace("int fe, int fo, int expected, int clears)", "int fe, int fo, int mm, int expected, int clears)")
s=s.replace("off_chan_calls=off_module_calls=programmed=0; fail_enable=fe; fail_off=fo;",
"""off_chan_calls=off_module_calls=programmed=0; fail_enable=fe; fail_off=fo; mismatch=mm;
    values[REG_CHAN_EN]=mm==1 ? 1 : mm==5 ? 2 : 0;
    values[REG_MODULE_EN]=(mm==1 || mm==2 || mm==5) ? 1 : 0;
    if (mm==6) bad_read=1;""")
s=s.replace("==(fo!=0)","==(fo!=0 || mm==1 || mm==2 || mm==6)")
s=s.replace("programmed==(fo ? 0 : 50)","programmed==((fo || mm==1 || mm==2 || mm==6) ? 0 : 50)")
s=s.replace("check_enable(0,0,0,1);","check_enable(0,0,0,0,1);")
for n in range(1,5):
    s=s.replace(f"check_enable({n},0,-EIO,2);",f"check_enable({n},0,0,-EIO,2);")
s=s.replace("check_enable(0,1,-EIO,1);","check_enable(0,1,0,-EIO,1);")
s=s.replace("check_enable(0,2,-EIO,1);","""check_enable(0,2,0,-EIO,1);
    check_enable(0,0,1,-EIO,1);    /* cleared-write success; channel still on */
    check_enable(0,0,2,-EIO,1);    /* cleared-write success; module wrong */
    check_enable(0,0,3,-EIO,2);    /* enabled-write success; channel missing; rollback */
    check_enable(0,0,4,-EIO,2);    /* enabled-write success; module missing; rollback */
    check_enable(0,0,5,0,1);       /* shared module powered by unrelated channel */
    check_enable(0,0,6,-ENXIO,1);  /* readback lost; uncertain OFF blocks start */""")
s=s.replace("17 thermal, fault-latch and torch rollback cases","23 thermal, fail-off and real-command readback cases")
(d/"test-torch-driver-v4.py").write_text(s)
