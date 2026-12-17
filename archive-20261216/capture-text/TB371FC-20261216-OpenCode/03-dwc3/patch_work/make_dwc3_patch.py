from pathlib import Path
base = Path(r'D:\capture\TB371FC-20261216-OpenCode\03-dwc3\patch_work')
s = (base / 'gadget.c.orig').read_text(encoding='utf-8')
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)

rep("""\tret = dwc3_gadget_start_config(dwc, 0);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to config endpoints\\n\");
\t\treturn ret;
\t}

\tdep = dwc->eps[0];
\tdep->flags = 0;
\tret = __dwc3_gadget_ep_enable(dep, DWC3_DEPCFG_ACTION_INIT);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to enable %s\\n\", dep->name);
\t\tgoto err0;
\t}

\tdep = dwc->eps[1];
\tdep->flags = 0;
\tret = __dwc3_gadget_ep_enable(dep, DWC3_DEPCFG_ACTION_INIT);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to enable %s\\n\", dep->name);
\t\tgoto err1;
\t}
""",
"""\tret = dwc3_gadget_start_config(dwc, 0);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to config endpoints: %d\\n\", ret);
\t\treturn ret;
\t}

\tdep = dwc->eps[0];
\tdep->flags = 0;
\tret = __dwc3_gadget_ep_enable(dep, DWC3_DEPCFG_ACTION_INIT);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to enable %s: %d\\n\", dep->name, ret);
\t\tgoto err0;
\t}

\tdep = dwc->eps[1];
\tdep->flags = 0;
\tret = __dwc3_gadget_ep_enable(dep, DWC3_DEPCFG_ACTION_INIT);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to enable %s: %d\\n\", dep->name, ret);
\t\tgoto err1;
\t}
""")

rep("""\tret = dwc3_gadget_set_ep_config(dep, action);
\tif (ret)
\t\treturn ret;

\tret = dwc3_gadget_set_xfer_resource(dep);
\tif (ret)
\t\treturn ret;
""",
"""\tret = dwc3_gadget_set_ep_config(dep, action);
\tif (ret) {
\t\tdev_err(dwc->dev, \"%s: set_ep_config failed: %d\\n\",
\t\t\tdep->name, ret);
\t\treturn ret;
\t}

\tret = dwc3_gadget_set_xfer_resource(dep);
\tif (ret) {
\t\tdev_err(dwc->dev, \"%s: set_xfer_resource failed: %d\\n\",
\t\t\tdep->name, ret);
\t\treturn ret;
\t}
""")

rep("""\tdwc3_event_buffers_setup(dwc);
\t__dwc3_gadget_start(dwc);
\treturn dwc3_gadget_run_stop(dwc, true);
""",
"""\tdwc3_event_buffers_setup(dwc);

\tret = __dwc3_gadget_start(dwc);
\tif (ret) {
\t\tdev_err(dwc->dev, \"failed to start gadget: %d\\n\", ret);
\t\treturn ret;
\t}

\treturn dwc3_gadget_run_stop(dwc, true);
""")
(base / 'gadget.c.new').write_text(s, encoding='utf-8', newline='')
print('ok', len(s))
