from pathlib import Path
base = Path(r'D:\capture\TB371FC-20261216-OpenCode\10-charge\patch_work')
s = (base / 'tb371fc_smb1396_pps.c.orig').read_text(encoding='utf-8')
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

rep("""\tenum cp_state state;
\tbool switcher_en;
\tbool pps_unsupported;
""",
"""\tenum cp_state state;
\tbool switcher_en;
\tbool pps_unsupported;
\tbool hw_initialized;
""")

rep("""\tif (!enable) {
\t\tif (chip->state != CP_IDLE)
\t\t\tsmb_stop_cp(chip, tcpm_psy, \"disabled_by_param\", 0);
\t\tgoto out_resched;
\t}

\tif ((chip->state == CP_STARTING || chip->state == CP_ACTIVE) &&
""",
"""\tif (!enable) {
\t\tif (chip->state != CP_IDLE)
\t\t\tsmb_stop_cp(chip, tcpm_psy, \"disabled_by_param\", 0);
\t\tgoto out_resched;
\t}

\tif (!chip->hw_initialized) {
\t\trc = smb_hw_init(chip);
\t\tif (rc) {
\t\t\tdev_err_ratelimited(&chip->client->dev,
\t\t\t\t\t    \"SMB1396 init failed: %d\\n\", rc);
\t\t\tgoto out_resched;
\t\t}
\t\tchip->hw_initialized = true;
\t}

\tif ((chip->state == CP_STARTING || chip->state == CP_ACTIVE) &&
""")

rep("""\trc = smb_hw_init(chip);
\tif (rc)
\t\treturn rc;

\tpsy_cfg.drv_data = chip;
""",
"""\tif (enable) {
\t\trc = smb_hw_init(chip);
\t\tif (rc)
\t\t\treturn rc;
\t\tchip->hw_initialized = true;
\t}

\tpsy_cfg.drv_data = chip;
""")

rep("""\tint attempt, rc;

\tcancel_delayed_work_sync(&chip->poll_work);
\tmutex_lock(&chip->lock);
\tfor (attempt = 0; attempt < 3; attempt++) {
\t\trc = smb_stop_cp(chip, tcpm_psy, \"driver_teardown\", 0);
\t\tif (!rc)
\t\t\tbreak;
\t\tif (attempt < 2)
\t\t\tmsleep(20);
\t}
\tif (rc)
\t\tdev_err(&client->dev, \"PPS stop unconfirmed during teardown: %d\\n\", rc);
\tmutex_unlock(&chip->lock);
""",
"""\tint attempt, rc = 0;

\tcancel_delayed_work_sync(&chip->poll_work);
\tmutex_lock(&chip->lock);
\tif (chip->hw_initialized) {
\t\tfor (attempt = 0; attempt < 3; attempt++) {
\t\t\trc = smb_stop_cp(chip, tcpm_psy, \"driver_teardown\", 0);
\t\t\tif (!rc)
\t\t\t\tbreak;
\t\t\tif (attempt < 2)
\t\t\t\tmsleep(20);
\t\t}
\t\tif (rc)
\t\t\tdev_err(&client->dev, \"PPS stop unconfirmed during teardown: %d\\n\", rc);
\t}
\tmutex_unlock(&chip->lock);
""")

(base / 'tb371fc_smb1396_pps.c.new').write_text(s, encoding='utf-8', newline='\r\n')
print('ok', len(s))
