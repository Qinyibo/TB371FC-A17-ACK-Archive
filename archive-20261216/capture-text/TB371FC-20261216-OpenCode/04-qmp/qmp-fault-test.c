/*
 * Offline fault-injection model for drivers/phy/qualcomm/phy-qcom-qmp-combo.c
 * (QMP combo Type-C switch/mux and USB PHY clock/count ownership).
 *
 * This is NOT kernel code and does not touch hardware. It extracts the
 * relevant state machine (com_init/com_exit, usb_power_on/off, usb_init/exit,
 * typec_switch_set, typec_mux_set) with mocks for common PHY ownership,
 * clk/reset/regulator and fault injection. Runtime PM callbacks are left
 * untouched by the candidate and are not modeled here. Compile with -DORIGINAL
 * for the unpatched baseline; omit it for qmp-return-count.patch.
 */
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

enum qmpphy_mode { QMPPHY_MODE_USB3_ONLY, QMPPHY_MODE_USB3DP, QMPPHY_MODE_DP_ONLY };
enum typec_orientation { TYPEC_ORIENTATION_NONE, TYPEC_ORIENTATION_NORMAL, TYPEC_ORIENTATION_REVERSE };
enum { USB_TYPEC_DP_SID = 0xff01,
       TYPEC_DP_STATE_C = 1, TYPEC_DP_STATE_D = 2, TYPEC_DP_STATE_E = 3, TYPEC_DP_STATE_F = 4 };

struct qmp_combo {
    int init_count;
    enum qmpphy_mode qmpphy_mode;
    unsigned int usb_init_count;
    unsigned int dp_init_count;
    bool dp_powered_on;
    bool usb_pipe_clk_on;
    bool com_resources_on;
    enum typec_orientation orientation;
};

/* Resource/fault-injection mocks. */
static int pipe_level;              /* 0 = pipe_clk off, 1 = pipe_clk on */
static int double_disable;          /* clk_disable_unprepare on an off pipe_clk */
static int double_enable;           /* clk_prepare_enable on an on pipe_clk */
static int double_com_disable;      /* common PHY clocks/regulators torn down twice */
static int underflow_usb_count;     /* usb_init_count-- at zero */
static int underflow_init_count;    /* init_count < 0 */
static int com_init_calls, com_exit_calls;
static int power_on_calls, power_off_calls, dp_aux_calls;
static int fail_com_init_force;     /* nonzero error for com_init(force=true) */
static int fail_com_init_any;       /* nonzero error for com_init(force=false) */
static int fail_power_on;           /* nonzero error for usb_power_on (after pipe on) */

static void reset_mocks(void)
{
    pipe_level = double_disable = double_enable = double_com_disable = 0;
    underflow_usb_count = underflow_init_count = 0;
    com_init_calls = com_exit_calls = 0;
    power_on_calls = power_off_calls = dp_aux_calls = 0;
    fail_com_init_force = fail_com_init_any = fail_power_on = 0;
}

static int pipe_prepare(void)
{
    if (pipe_level != 0)
        double_enable++;
    pipe_level = 1;
    return 0;
}

static void pipe_unprepare(void)
{
    if (pipe_level <= 0) {
        double_disable++;
        return;
    }
    pipe_level--;
}

static int qmp_combo_com_init(struct qmp_combo *qmp, bool force)
{
    int ret;

    if (!force && qmp->init_count++)
        return 0;

    com_init_calls++;
    ret = force ? fail_com_init_force : fail_com_init_any;
    if (ret) {
#ifdef ORIGINAL
        qmp->init_count--;
#else
        if (!force)
            qmp->init_count--;
#endif
        return ret;
    }
    qmp->com_resources_on = true;
    return 0;
}

static int qmp_combo_com_exit(struct qmp_combo *qmp, bool force)
{
    com_exit_calls++;
    if (!force && --qmp->init_count) {
        if (qmp->init_count < 0)
            underflow_init_count++;
        return 0;
    }
    if (qmp->init_count < 0)
        underflow_init_count++;
#ifdef ORIGINAL
    if (!qmp->com_resources_on)
        double_com_disable++;
    qmp->com_resources_on = false;
#else
    if (!qmp->com_resources_on)
        return 0;
    qmp->com_resources_on = false;
#endif
    return 0;
}

#ifdef ORIGINAL
static int qmp_combo_usb_power_on(struct qmp_combo *qmp)
{
    (void)qmp;
    power_on_calls++;
    if (pipe_prepare())
        return -EIO;
    if (fail_power_on) {
        int ret = fail_power_on;
        pipe_unprepare();       /* err_disable_pipe_clk */
        return ret;
    }
    return 0;
}

static int qmp_combo_usb_power_off(struct qmp_combo *qmp)
{
    (void)qmp;
    power_off_calls++;
    pipe_unprepare();
    return 0;
}
#else
static int qmp_combo_usb_power_on(struct qmp_combo *qmp)
{
    power_on_calls++;
    if (!qmp->usb_pipe_clk_on) {
        if (pipe_prepare())
            return -EIO;
        qmp->usb_pipe_clk_on = true;
    }
    if (fail_power_on) {
        int ret = fail_power_on;
        pipe_unprepare();       /* err_disable_pipe_clk */
        qmp->usb_pipe_clk_on = false;
        return ret;
    }
    return 0;
}

static int qmp_combo_usb_power_off(struct qmp_combo *qmp)
{
    power_off_calls++;
    if (qmp->usb_pipe_clk_on) {
        pipe_unprepare();
        qmp->usb_pipe_clk_on = false;
    }
    return 0;
}
#endif

static int qmp_combo_usb_init(struct qmp_combo *qmp)
{
    int ret;

    ret = qmp_combo_com_init(qmp, false);
    if (ret)
        return ret;
    ret = qmp_combo_usb_power_on(qmp);
    if (ret) {
        qmp_combo_com_exit(qmp, false);
        return ret;
    }
    qmp->usb_init_count++;
    return 0;
}

static int qmp_combo_usb_exit(struct qmp_combo *qmp)
{
    int ret;

    ret = qmp_combo_usb_power_off(qmp);
    if (ret)
        return ret;
    ret = qmp_combo_com_exit(qmp, false);
    if (ret)
        return ret;

#ifdef ORIGINAL
    if (qmp->usb_init_count == 0)
        underflow_usb_count++;
    qmp->usb_init_count--;
#else
    if (qmp->usb_init_count)
        qmp->usb_init_count--;
#endif
    return 0;
}

static int qmp_combo_typec_switch_set(struct qmp_combo *qmp,
                                      enum typec_orientation orientation)
{
#ifdef ORIGINAL
    if (orientation == qmp->orientation || orientation == TYPEC_ORIENTATION_NONE)
        return 0;

    qmp->orientation = orientation;
    if (qmp->init_count) {
        if (qmp->usb_init_count)
            qmp_combo_usb_power_off(qmp);
        qmp_combo_com_exit(qmp, true);
        qmp_combo_com_init(qmp, true);
        if (qmp->usb_init_count)
            qmp_combo_usb_power_on(qmp);
        if (qmp->dp_init_count)
            dp_aux_calls++;
    }
    return 0;
#else
    enum typec_orientation old_orientation;
    int ret = 0;

    if (orientation == qmp->orientation || orientation == TYPEC_ORIENTATION_NONE)
        return 0;

    old_orientation = qmp->orientation;
    qmp->orientation = orientation;
    if (qmp->init_count) {
        if (qmp->usb_init_count) {
            ret = qmp_combo_usb_power_off(qmp);
            if (ret)
                goto err_restore_orientation;
        }
        qmp_combo_com_exit(qmp, true);

        ret = qmp_combo_com_init(qmp, true);
        if (ret)
            goto err_restore_orientation;
        if (qmp->usb_init_count) {
            ret = qmp_combo_usb_power_on(qmp);
            if (ret)
                goto err_restore_orientation;
        }
        if (qmp->dp_init_count)
            dp_aux_calls++;
    }
    return 0;

err_restore_orientation:
    qmp->orientation = old_orientation;
    return ret;
#endif
}

static int qmp_typec_mux_set(struct qmp_combo *qmp, unsigned int svid, int state_mode)
{
    enum qmpphy_mode new_mode;

    if (svid == USB_TYPEC_DP_SID) {
        switch (state_mode) {
        case TYPEC_DP_STATE_C:
        case TYPEC_DP_STATE_E:
            new_mode = QMPPHY_MODE_DP_ONLY;
            break;
        case TYPEC_DP_STATE_D:
        case TYPEC_DP_STATE_F:
        default:
            new_mode = QMPPHY_MODE_USB3DP;
            break;
        }
    } else {
        new_mode = QMPPHY_MODE_USB3_ONLY;
    }

    if (new_mode == qmp->qmpphy_mode)
        return 0;
    if (qmp->qmpphy_mode != QMPPHY_MODE_USB3_ONLY && qmp->dp_powered_on)
        return 0;

#ifdef ORIGINAL
    qmp->qmpphy_mode = new_mode;
    if (qmp->init_count) {
        if (qmp->usb_init_count)
            qmp_combo_usb_power_off(qmp);
        qmp_combo_com_exit(qmp, true);
        qmp_combo_com_init(qmp, true);
        if (new_mode == QMPPHY_MODE_DP_ONLY) {
            if (qmp->usb_init_count)
                qmp->usb_init_count--;
        }
        if (new_mode == QMPPHY_MODE_USB3DP || new_mode == QMPPHY_MODE_USB3_ONLY) {
            qmp_combo_usb_power_on(qmp);
            if (!qmp->usb_init_count)
                qmp->usb_init_count++;
        }
        if (new_mode == QMPPHY_MODE_DP_ONLY || new_mode == QMPPHY_MODE_USB3DP) {
            if (qmp->dp_init_count)
                dp_aux_calls++;
        }
    }
    return 0;
#else
    enum qmpphy_mode old_mode = qmp->qmpphy_mode;
    int ret;

    qmp->qmpphy_mode = new_mode;
    if (qmp->init_count) {
        if (qmp->usb_init_count)
            qmp_combo_usb_power_off(qmp);
        qmp_combo_com_exit(qmp, true);

        ret = qmp_combo_com_init(qmp, true);
        if (ret) {
            qmp->qmpphy_mode = old_mode;
            return ret;
        }
        if (new_mode == QMPPHY_MODE_DP_ONLY) {
            if (qmp->usb_init_count)
                qmp->usb_init_count--;
        }
        if (new_mode == QMPPHY_MODE_USB3DP || new_mode == QMPPHY_MODE_USB3_ONLY) {
            ret = qmp_combo_usb_power_on(qmp);
            if (ret) {
                qmp->qmpphy_mode = old_mode;
                return ret;
            }
            if (!qmp->usb_init_count)
                qmp->usb_init_count++;
        }
        if (new_mode == QMPPHY_MODE_DP_ONLY || new_mode == QMPPHY_MODE_USB3DP) {
            if (qmp->dp_init_count)
                dp_aux_calls++;
        }
    }
    return 0;
#endif
}

/* Test helpers. */
static int checks, failures;

static void check(int cond, const char *name)
{
    checks++;
    if (!cond) {
        failures++;
        printf("FAIL: %s\n", name);
    }
}

static void setup_usb_active(struct qmp_combo *q, int with_dp)
{
    int keep_pipe;
    bool keep_flag;

    memset(q, 0, sizeof(*q));
    reset_mocks();
    q->qmpphy_mode = with_dp ? QMPPHY_MODE_DP_ONLY : QMPPHY_MODE_USB3_ONLY;
    q->orientation = TYPEC_ORIENTATION_NORMAL;
    if (with_dp) {
        q->init_count = 1;      /* dp consumer */
        q->dp_init_count = 1;
        q->com_resources_on = true;
    } else {
        int r = qmp_combo_usb_init(q);
        (void)r;
    }
    /* Reset counters after setup while preserving active clock state. */
    keep_pipe = pipe_level;
    keep_flag = q->usb_pipe_clk_on;
    reset_mocks();
    pipe_level = keep_pipe;
    q->usb_pipe_clk_on = keep_flag;
}

int main(void)
{
    struct qmp_combo q;
    int ret;

#ifdef ORIGINAL
    printf("MODE=ORIGINAL (unpatched baseline)\n");
#else
    printf("MODE=CANDIDATE (qmp-return-count.patch)\n");
#endif

    /* 1. com_init(force=true) failure must not decrement init_count. */
    memset(&q, 0, sizeof(q));
    reset_mocks();
    q.init_count = 1;
    fail_com_init_force = -EIO;
    ret = qmp_combo_com_init(&q, true);
    check(ret == -EIO, "com_init(force) returns injected error");
    check(q.init_count == 1, "com_init(force) failure preserves init_count");
    check(underflow_init_count == 0, "com_init(force) failure causes no init_count underflow");

    /* 2. usb_init power_on timeout must unwind com_init and leave pipe off. */
    memset(&q, 0, sizeof(q));
    reset_mocks();
    q.qmpphy_mode = QMPPHY_MODE_USB3_ONLY;
    fail_power_on = -ETIMEDOUT;
    ret = qmp_combo_usb_init(&q);
    check(ret == -ETIMEDOUT, "usb_init propagates power_on -110");
    check(q.init_count == 0, "usb_init failure unwinds init_count");
    check(q.usb_init_count == 0, "usb_init failure leaves usb_init_count 0");
    check(pipe_level == 0 && double_disable == 0, "usb_init failure cleans pipe_clk once");
    check(!q.com_resources_on && double_com_disable == 0, "usb_init failure cleans common PHY resources once");

    /* 3. mux_set power_on timeout from active USB: no duplicated pipe_clk
     * disable on the next mode switch; active USB ownership is preserved. */
    setup_usb_active(&q, 0);
    fail_power_on = -ETIMEDOUT;
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_D); /* USB3DP */
    check(ret == -ETIMEDOUT, "mux_set propagates power_on -110 (USB3DP)");
    check(q.usb_init_count == 1, "mux_set failed USB power_on preserves active USB ownership");
    check(q.qmpphy_mode == QMPPHY_MODE_USB3_ONLY, "mux_set restores old mode on power_on failure");
    check(pipe_level == 0 && double_disable == 0, "mux_set power_on failure has pipe_clk off, no double disable");
    fail_power_on = 0;
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_C); /* DP_ONLY */
    check(ret == 0, "mux_set after failed USB power_on can switch to DP_ONLY");
    check(double_disable == 0, "mux_set DP_ONLY does not double-disable pipe_clk");
    check(pipe_level == 0, "pipe_clk stays off after DP_ONLY");
    check(q.usb_init_count == 0, "DP_ONLY drops usb_init_count to 0 once");

    /* 4. mux_set USB3DP success, then DP_ONLY, then usb_exit: usb_exit must
     * not touch already-off pipe_clk or underflow usb_init_count. */
    setup_usb_active(&q, 0);
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_D); /* USB3DP */
    check(ret == 0 && q.usb_init_count == 1 && pipe_level == 1 && double_disable == 0,
          "mux_set USB3DP success keeps usb_init_count 1 and pipe_clk on");
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_C); /* DP_ONLY */
    check(ret == 0 && q.usb_init_count == 0 && pipe_level == 0 && double_disable == 0,
          "mux_set DP_ONLY turns USB off and decrements count");
    ret = qmp_combo_usb_exit(&q);
    check(ret == 0, "usb_exit after DP_ONLY returns 0");
    check(double_disable == 0 && pipe_level == 0, "usb_exit after DP_ONLY does not double-disable pipe_clk");
    check(underflow_usb_count == 0, "usb_exit after DP_ONLY has no usb_init_count underflow");
    check(q.init_count == 0, "usb_exit after DP_ONLY releases com init_count");

    /* 5. mux_set power_on failure when usb_init_count was 0 (DP active). */
    setup_usb_active(&q, 1); /* init_count=1, dp_init_count=1, usb=0, DP_ONLY */
    fail_power_on = -ETIMEDOUT;
    ret = qmp_typec_mux_set(&q, 0, 0); /* USB3_ONLY */
    check(ret == -ETIMEDOUT, "mux_set from DP-only propagates power_on error");
    check(q.usb_init_count == 0, "mux_set from DP-only failure does not increment usb_init_count");
    check(q.qmpphy_mode == QMPPHY_MODE_DP_ONLY, "mux_set from DP-only restores mode on failure");
    check(pipe_level == 0 && double_disable == 0, "mux_set from DP-only leaves pipe_clk off cleanly");
    fail_power_on = 0;
    ret = qmp_typec_mux_set(&q, 0, 0); /* retry USB3_ONLY */
    check(ret == 0 && q.usb_init_count == 1 && pipe_level == 1,
          "mux_set retry USB3_ONLY succeeds and enables pipe_clk once");
    check(double_disable == 0, "mux_set retry has no double disable");

    /* 6. switch_set orientation change power_on failure: rollback and no
     * duplicate disable on subsequent orientation switch/retry. */
    setup_usb_active(&q, 0);
    fail_power_on = -ETIMEDOUT;
    ret = qmp_combo_typec_switch_set(&q, TYPEC_ORIENTATION_REVERSE);
    check(ret == -ETIMEDOUT, "switch_set propagates power_on -110");
    check(q.orientation == TYPEC_ORIENTATION_NORMAL, "switch_set restores old orientation on failure");
    check(q.usb_init_count == 1, "switch_set failure preserves active USB ownership");
    check(pipe_level == 0 && double_disable == 0, "switch_set failure leaves pipe_clk off cleanly");
    fail_power_on = 0;
    ret = qmp_combo_typec_switch_set(&q, TYPEC_ORIENTATION_NORMAL);
    check(ret == 0 && double_disable == 0, "switch_set no-op after failure does not double-disable pipe_clk");
    ret = qmp_combo_typec_switch_set(&q, TYPEC_ORIENTATION_REVERSE);
    check(ret == 0 && q.orientation == TYPEC_ORIENTATION_REVERSE && q.usb_init_count == 1 && pipe_level == 1,
          "switch_set can retry and succeed after power_on failure");
    check(double_disable == 0, "switch_set retry has no double disable");

    /* 7. switch_set com_init(force=true) failure must skip power_on/dp_aux,
     * restore orientation, and keep counts consistent. */
    setup_usb_active(&q, 0);
    fail_com_init_force = -EIO;
    ret = qmp_combo_typec_switch_set(&q, TYPEC_ORIENTATION_REVERSE);
    check(ret == -EIO, "switch_set propagates com_init(force) error");
    check(power_on_calls == 0 && dp_aux_calls == 0, "switch_set com_init failure skips power_on/dp_aux");
    check(q.orientation == TYPEC_ORIENTATION_NORMAL, "switch_set com_init failure restores orientation");
    check(q.usb_init_count == 1 && q.init_count == 1, "switch_set com_init failure keeps counts consistent");
    check(pipe_level == 0 && double_disable == 0, "switch_set com_init failure has pipe_clk off cleanly");
    check(!q.com_resources_on && double_com_disable == 0, "switch_set com_init failure marks common resources off cleanly");
    fail_com_init_force = 0;
    ret = qmp_combo_typec_switch_set(&q, TYPEC_ORIENTATION_NORMAL);
    check(ret == 0 && double_com_disable == 0 && double_disable == 0,
          "switch_set after com_init(force) failure has no double disable");

    /* 8. mux_set com_init(force=true) failure must skip power_on/dp_aux. */
    setup_usb_active(&q, 0);
    fail_com_init_force = -EIO;
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_D);
    check(ret == -EIO, "mux_set propagates com_init(force) error");
    check(power_on_calls == 0 && dp_aux_calls == 0, "mux_set com_init failure skips power_on/dp_aux");
    check(q.qmpphy_mode == QMPPHY_MODE_USB3_ONLY, "mux_set com_init failure restores qmpphy_mode");
    check(q.usb_init_count == 1 && q.init_count == 1, "mux_set com_init failure keeps counts consistent");
    check(pipe_level == 0 && double_disable == 0, "mux_set com_init failure leaves pipe_clk off cleanly");
    check(!q.com_resources_on && double_com_disable == 0, "mux_set com_init failure marks common resources off cleanly");
    fail_com_init_force = 0;
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_D);
    check(ret == 0 && q.qmpphy_mode == QMPPHY_MODE_USB3DP && q.usb_init_count == 1 &&
                  q.init_count == 1 && pipe_level == 1 && q.com_resources_on,
          "mux_set can retry and succeed after com_init(force) failure");
    check(double_com_disable == 0 && double_disable == 0,
          "mux_set retry after com_init failure has no double disable");

    /* 9. Normal usb_init -> usb_exit round trip. */
    memset(&q, 0, sizeof(q));
    reset_mocks();
    q.qmpphy_mode = QMPPHY_MODE_USB3_ONLY;
    ret = qmp_combo_usb_init(&q);
    check(ret == 0 && q.init_count == 1 && q.usb_init_count == 1 && pipe_level == 1 && q.com_resources_on,
          "usb_init success sets counts, common resources and pipe_clk");
    ret = qmp_combo_usb_exit(&q);
    check(ret == 0 && q.init_count == 0 && q.usb_init_count == 0 && pipe_level == 0 && !q.com_resources_on,
          "usb_exit success clears counts, common resources and pipe_clk");
    check(double_disable == 0 && double_com_disable == 0 && double_enable == 0 &&
                  underflow_usb_count == 0 && underflow_init_count == 0,
          "normal usb init/exit has no resource ownership warnings");

    /* 10. com_init(force) failure followed by usb_exit must not double-disable
     * common PHY clocks/regulators or pipe_clk. */
    setup_usb_active(&q, 0);
    fail_com_init_force = -EIO;
    ret = qmp_typec_mux_set(&q, USB_TYPEC_DP_SID, TYPEC_DP_STATE_D);
    check(ret == -EIO && !q.com_resources_on && q.init_count == 1 && q.usb_init_count == 1,
          "com_init(force) failure leaves common resources off with counts preserved");
    fail_com_init_force = 0;
    ret = qmp_combo_usb_exit(&q);
    check(ret == 0 && q.init_count == 0 && q.usb_init_count == 0 && !q.com_resources_on && pipe_level == 0,
          "usb_exit after com_init failure releases com ownership cleanly");
    check(double_com_disable == 0 && double_disable == 0 && underflow_init_count == 0 && underflow_usb_count == 0,
          "usb_exit after com_init failure has no double disable or underflow");

    printf("SUMMARY: checks=%d failures=%d\n", checks, failures);
#ifdef ORIGINAL
    return failures > 0 ? 0 : 1; /* expected: harness must detect baseline defects */
#else
    return failures == 0 ? 0 : 1;
#endif
}
