#!/usr/bin/env python3
"""Generate a raw-only HI1339 V4L2 bring-up driver from matching stock tables."""
import json
import pathlib
import re
import sys

out=pathlib.Path(__file__).resolve().parent
a,b=(json.loads((out/f'{s}-decoded-stock.json').read_text()) for s in ('ofilm','txd'))
assert a['register_blocks']==b['register_blocks']
blocks=dict(a['register_blocks'])
assert len(blocks[0x25b])==1984 and len(blocks[0x16])==len(blocks[0x12e])==90

old=pathlib.Path(sys.argv[1]).read_text()
s=old.replace('S5K4H7','HI1339').replace('s5k4h7','hi1339')
s=re.sub(r'/\*\n \* Samsung HI1339.*?\*/','/* TB371FC HI1339 raw-only qualification driver. */',s,count=1,flags=re.S)
s=s.replace('(366 * HZ_PER_MHZ)','(624 * HZ_PER_MHZ)').replace('292800000ULL','499200000ULL')
s=s.replace('CCI_REG16(0x0000)','CCI_REG16(0x0716)').replace('0x487b','0x1339')
s=s.replace('CCI_REG8(0x0100)','CCI_REG16(0x0b00)').replace('HI1339_MODE_STREAMING\t\t0x01','HI1339_MODE_STREAMING\t\t0x0100')
for line in s.splitlines(True):
    if line.startswith('#define HI1339_') and any(x in line for x in ('ORIENTATION','HFLIP','VFLIP','EXPOSURE','GAIN','FRAME_LENGTH')):
        s=s.replace(line,'')
s=s.replace('struct hi1339_reg_list {','struct hi1339_raw_reg { u16 reg; u16 value; u32 delay; };\n\nstruct hi1339_reg_list {').replace('const struct cci_reg_sequence *regs;', 'const struct hi1339_raw_reg *regs;')
for field in ('hblank','vblank','exposure','hflip','vflip'):
    s=s.replace(f'\tstruct v4l2_ctrl *{field};\n','')
x=s.index('static const u32 hi1339_mbus_formats')
y=s.index('static const struct hi1339_mode hi1339_modes',x)
def table(ident,records):
    data=[]
    for rec in records:
        assert (rec['op'],rec['address_type'],rec['data_type'],len(rec['data']))==(0,2,2,1)
        assert not rec['slave'] and 0<=rec['address']<=65535 and 0<=rec['data'][0]<=65535 and len(rec['delay_us'])<=1
        if rec['address']==0x0716: continue
        delay=rec['delay_us'][0] if rec['delay_us'] else 0
        assert 0<=delay<=100000
        data.append(f"\t{{ 0x{rec['address']:04x}, 0x{rec['data'][0]:04x}, {delay} }},")
    return f'static const struct hi1339_raw_reg {ident}[] = {{\n'+'\n'.join(data)+'\n};\n\n'
s=s[:x]+table('hi1339_common_regs',blocks[0x25b])+table('hi1339_4208x3120_regs',blocks[0x16])+table('hi1339_4208x2368_regs',blocks[0x12e])+s[y:]
s=s.replace('3264','4208').replace('2448','3120').replace('1836','2368').replace('.hts = 3580,','.hts = 0,').replace('.vts = 2530,','.vts = 3332,')
x=s.index('static int hi1339_set_ctrl')
y=s.index('static void hi1339_update_format',x)
s=s[:x]+'''static int hi1339_init_controls(struct hi1339 *sensor)
{
    struct v4l2_ctrl_handler *hdl = &sensor->ctrl_handler;
    int ret;
    ret = v4l2_ctrl_handler_init(hdl, 2);
    if (ret)
        return ret;
    sensor->link_freq = v4l2_ctrl_new_int_menu(hdl, NULL, V4L2_CID_LINK_FREQ,
                                              0, 0, hi1339_link_freq_menu);
    if (sensor->link_freq)
        sensor->link_freq->flags |= V4L2_CTRL_FLAG_READ_ONLY;
    sensor->pixel_rate = v4l2_ctrl_new_std(hdl, NULL, V4L2_CID_PIXEL_RATE,
                        HI1339_PIXEL_RATE, HI1339_PIXEL_RATE, 1, HI1339_PIXEL_RATE);
    if (sensor->pixel_rate)
        sensor->pixel_rate->flags |= V4L2_CTRL_FLAG_READ_ONLY;
    if (hdl->error) {
        ret = hdl->error;
        v4l2_ctrl_handler_free(hdl);
        return ret;
    }
    sensor->sd.ctrl_handler = hdl;
    return 0;
}

static u32 hi1339_get_format_code(struct hi1339 *sensor)
{
    /* RAW10 packet format is verified in the stock file. CFA phase still
     * needs a colour-target capture, so this module is not exposed to Camera2. */
    return MEDIA_BUS_FMT_SRGGB10_1X10;
}

''' + s[y:]
s=s.replace('\ts64 hblank, vblank, exposure_max;\n','')
x=s.index('\thblank = mode->hts')
y=s.index('\n}',x)
s=s[:x]+'\tsensor->mode = mode;\n\treturn 0;'+s[y:]
x=s.index('static int hi1339_enable_streams')
s=s[:x]+'''static int hi1339_write_stock_array(struct hi1339 *sensor,
                                     const struct hi1339_raw_reg *regs, size_t count)
{
    int ret;
    size_t i;
    for (i = 0; i < count; i++) {
        ret = cci_write(sensor->regmap, CCI_REG16(regs[i].reg), regs[i].value, NULL);
        if (ret) {
            dev_err(sensor->dev, "stock array stopped at index %zu reg %04x: %d\\n", i, regs[i].reg, ret);
            return ret;
        }
        if (regs[i].delay)
            fsleep(regs[i].delay);
    }
    return 0;
}

'''+s[x:]
x=s.index('\tret = cci_multi_reg_write(sensor->regmap, hi1339_common_regs')
y=s.index('\n\tif (!ret)\n\t\treturn 0;',x)
s=s[:x]+'''    ret = hi1339_write_stock_array(sensor, hi1339_common_regs, ARRAY_SIZE(hi1339_common_regs));
    if (!ret)
        ret = hi1339_write_stock_array(sensor, regs->regs, regs->num_regs);
    if (!ret)
        ret = cci_write(sensor->regmap, HI1339_REG_MODE_SELECT, HI1339_MODE_STREAMING, NULL);
    if (!ret)
        fsleep(5000);'''+s[y:]
x=s.index('static int hi1339_power_on')
y=s.index('static int hi1339_identify',x)
s=s[:x]+'''static int hi1339_power_on(struct device *dev)
{
    struct hi1339 *sensor = to_hi1339(dev_get_drvdata(dev));
    int ret;
    gpiod_set_value_cansleep(sensor->reset_gpio, 1);
    fsleep(1000);
    ret = regulator_enable(sensor->vddio);
    if (ret) return ret;
    fsleep(1000);
    ret = regulator_enable(sensor->vdda);
    if (ret) goto off_io;
    fsleep(1000);
    ret = regulator_enable(sensor->vddd);
    if (ret) goto off_analog;
    fsleep(1000);
    ret = clk_prepare_enable(sensor->xclk);
    if (ret) goto off_digital;
    fsleep(1000);
    gpiod_set_value_cansleep(sensor->reset_gpio, 0);
    fsleep(10000);
    return 0;
off_digital:
    regulator_disable(sensor->vddd);
off_analog:
    regulator_disable(sensor->vdda);
off_io:
    regulator_disable(sensor->vddio);
    return ret;
}
static int hi1339_power_off(struct device *dev)
{
    struct hi1339 *sensor = to_hi1339(dev_get_drvdata(dev));
    gpiod_set_value_cansleep(sensor->reset_gpio, 1);
    fsleep(1000);
    clk_disable_unprepare(sensor->xclk);
    regulator_disable(sensor->vddd);
    regulator_disable(sensor->vdda);
    regulator_disable(sensor->vddio);
    return 0;
}

'''+s[y:]
s=s.replace('"samsung,hi1339"','"lenovo,tb371fc-hi1339-raw"').replace('Samsung HI1339 image sensor driver','TB371FC HI1339 RAW10 qualification driver')
assert 'HI1339_MODE_STREAMING\t\t0x0100' in s
assert 'CCI_REG16(0x0b00)' in s
assert not any(x in s for x in ['cci_multi_reg_write','sensor->vflip','sensor->exposure','CCI_REG8','0x0340'])
(out/'hi1339-raw.c').write_text(s)
