from pathlib import Path
import subprocess, sys, difflib
src=Path(sys.argv[1])
out=Path(sys.argv[2])
old=src.read_text(encoding="utf-8")
s=old
def swap(a,b):
    global s
    assert s.count(a)==1, (a[:70],s.count(a))
    s=s.replace(a,b,1)
a=s.index("static std::string find_flash_led_brightness_path(")
b=s.index("static std::string resolve_char_devnode(",a)
s=s[:a]+r'''/*
 * Do not use generic LED brightness. Its sysfs store queues async work
 * and accepts the request even when the PMIC fails to apply it.
 * The TB371FC-specific endpoint is opt-in, synchronous and must return
 * hardware-confirmed 0/1. It is absent on the unmodified kernel.
 */
static constexpr char kTorchGate[] =
    "/sys/class/leds/white:torch/device/tb371fc_torch_sync";
static constexpr char kTorchOfNode[] =
    "/sys/class/leds/white:torch/device/of_node";
static constexpr char kTorchExpectedNode[] =
    "/sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@5/led-controller@d300";

static int read_torch_state() {
    char node[4096];
    if (!realpath(kTorchOfNode, node) || strcmp(node, kTorchExpectedNode) != 0)
        return -ENODEV;
    int fd = open(kTorchGate, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -errno;
    char value[4] {};
    ssize_t got;
    do { got = read(fd, value, sizeof(value)); } while (got < 0 && errno == EINTR);
    int e = got < 0 ? -errno : -EIO;
    close(fd);
    if (got == 2 && value[1] == '\n' && (value[0] == '0' || value[0] == '1'))
        return value[0] - '0';
    return e;
}

static int set_torch_state(bool enabled) {
    int state = read_torch_state();
    if (state < 0) return state;
    if (state == (int)enabled) return 0;
    int fd = open(kTorchGate, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -errno;
    const char buf[] = { enabled ? '1' : '0', '\n' };
    ssize_t n;
    do { n = write(fd, buf, sizeof(buf)); } while (n < 0 && errno == EINTR);
    int ret = n < 0 ? -errno : n == sizeof(buf) ? 0 : -EIO;
    close(fd);
    if (ret < 0) return ret;
    return read_torch_state() == (int)enabled ? 0 : -EIO;
}

static bool write_flash_torch_hw(bool enabled) {
    return set_torch_state(enabled) == 0;
}

'''+s[b:]
s=s.replace("!find_flash_led_brightness_path().empty()", "read_torch_state() >= 0")
swap("cam_id == 0 ? (uint8_t)ACAMERA_FLASH_INFO_AVAILABLE_TRUE",
     "(cam_id == 0 && read_torch_state() >= 0) ? (uint8_t)ACAMERA_FLASH_INFO_AVAILABLE_TRUE")
a=s.index("    if (cam_id == 0) {\n        add_u8(ACAMERA_CONTROL_AE_AVAILABLE_MODES,")
b=s.index("    add_i32(ACAMERA_CONTROL_AE_AVAILABLE_TARGET_FPS_RANGES",a)
s=s[:a]+"""    add_u8(ACAMERA_CONTROL_AE_AVAILABLE_MODES,
           {ACAMERA_CONTROL_AE_MODE_OFF, ACAMERA_CONTROL_AE_MODE_ON});
"""+s[b:]
swap("uint8_t flash_state = (dev->cam_id == 0)",
     "uint8_t flash_state = (dev->cam_id == 0 && read_torch_state() >= 0)")
swap("""                if (want_torch != dev->cam_torch_on) {
                    write_flash_torch_hw(want_torch);
                    dev->cam_torch_on = want_torch;
                }
                if (dev->cam_torch_on) {
                    flash_state = ACAMERA_FLASH_STATE_FIRED;
                }""",
     """                if (want_torch != dev->cam_torch_on) {
                    if (write_flash_torch_hw(want_torch))
                        dev->cam_torch_on = want_torch;
                    else
                        flash_state = ACAMERA_FLASH_STATE_UNAVAILABLE;
                }
                if (dev->cam_torch_on && flash_state != ACAMERA_FLASH_STATE_UNAVAILABLE) {
                    flash_state = ACAMERA_FLASH_STATE_FIRED;
                }""")
swap("""        if (!write_flash_torch_hw(enabled)) {
            return -ENOSYS;
        }""",
     """        const int rc = set_torch_state(enabled);
        if (rc < 0) return rc == -ENODEV ? -ENOSYS : rc;""")
swap("""                write_flash_torch_hw(false);
                g_ext_torch_enabled = false;""",
     """                if (!write_flash_torch_hw(false))
                    return -EIO;
                g_ext_torch_enabled = false;""")
swap("""                restore_avail = read_torch_state() >= 0;""",
     """                restore_avail = read_torch_state() == 0;""")
rel="tools/camera/s5k4h7-rawcal/tb371fc_camera_provider_rear_color.cpp"
patch="".join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),"a/"+rel,"b/"+rel))
out.joinpath("torch-hal-conditional.patch").write_text(patch,encoding="utf-8")
out.joinpath(src.name).write_text(s,encoding="utf-8")
