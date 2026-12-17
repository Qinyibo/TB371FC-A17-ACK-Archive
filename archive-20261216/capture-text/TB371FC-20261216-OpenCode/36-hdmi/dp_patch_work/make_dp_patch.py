from pathlib import Path
p=Path(r'D:\capture\TB371FC-20261216-OpenCode\36-hdmi\dp_patch_work\dp_ctrl.c.orig')
s=p.read_text(encoding='utf-8')
old1="""\tphy_configure(phy, &ctrl->phy_opts);
\tphy_power_on(phy);
"""
new1="""\tret = phy_configure(phy, &ctrl->phy_opts);
\tif (ret) {
\t\tDRM_ERROR(\"Failed to configure PHY. ret=%d\\n\", ret);
\t\treturn ret;
\t}

\tret = phy_power_on(phy);
\tif (ret) {
\t\tDRM_ERROR(\"Failed to power on PHY. ret=%d\\n\", ret);
\t\treturn ret;
\t}
"""
assert s.count(old1)==1
s=s.replace(old1,new1)
old2="""\tif (force_link_train || !msm_dp_ctrl_channel_eq_ok(ctrl))
\t\tmsm_dp_ctrl_link_retrain(ctrl);

\t/* stop txing train pattern to end link training */
\tmsm_dp_ctrl_clear_training_pattern(ctrl, DP_PHY_DPRX);
"""
new2="""\tif (force_link_train || !msm_dp_ctrl_channel_eq_ok(ctrl)) {
\t\tret = msm_dp_ctrl_link_retrain(ctrl);
\t\tif (ret) {
\t\t\tDRM_ERROR(\"Link retrain failed. ret=%d\\n\", ret);

\t\t\t/* stop txing train pattern and unwind partial stream state */
\t\t\tmsm_dp_ctrl_clear_training_pattern(ctrl, DP_PHY_DPRX);
\t\t\tif (ctrl->stream_clks_on) {
\t\t\t\tclk_disable_unprepare(ctrl->pixel_clk);
\t\t\t\tctrl->stream_clks_on = false;
\t\t\t}
\t\t\tdev_pm_opp_set_rate(ctrl->dev, 0);
\t\t\tmsm_dp_ctrl_deinitialize_mainlink(ctrl);
\t\t\tgoto end;
\t\t}
\t}

\t/* stop txing train pattern to end link training */
\tmsm_dp_ctrl_clear_training_pattern(ctrl, DP_PHY_DPRX);
"""
assert s.count(old2)==1
s=s.replace(old2,new2)
old3="""\tmsm_dp_ctrl_core_clk_enable(&ctrl->msm_dp_ctrl);

\tif (ctrl->link->sink_request & DP_TEST_LINK_PHY_TEST_PATTERN) {
"""
new3="""\trc = msm_dp_ctrl_core_clk_enable(&ctrl->msm_dp_ctrl);
\tif (rc) {
\t\tDRM_ERROR(\"Failed to enable core clocks. rc=%d\\n\", rc);
\t\treturn rc;
\t}

\tif (ctrl->link->sink_request & DP_TEST_LINK_PHY_TEST_PATTERN) {
"""
assert s.count(old3)==1
s=s.replace(old3,new3)
Path(r'D:\capture\TB371FC-20261216-OpenCode\36-hdmi\dp_patch_work\dp_ctrl.c.new').write_text(s,encoding='utf-8',newline='')
print('ok', len(s))
