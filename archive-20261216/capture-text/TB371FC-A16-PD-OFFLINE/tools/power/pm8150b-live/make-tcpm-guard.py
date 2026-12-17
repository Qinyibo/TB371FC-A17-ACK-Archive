import difflib
from pathlib import Path
import sys
src, out = map(Path, sys.argv[1:])
old = src.read_text()
s = old
def edit(a,b):
    global s
    if s.count(a) != 1:
        raise SystemExit("reference mismatch " + repr(a[:70]))
    s = s.replace(a,b,1)
edit('static int tcpm_pd_select_pdo(struct tcpm_port *port, int *sink_pdo,',
'''/* Board-scoped qualification mode. This does NOT enforce charger ICL. */
static bool tcpm_fixed_5v_test_only(struct tcpm_port *port)
{
	return fwnode_property_read_bool(port->tcpc->fwnode,
					 "lenovo,fixed-5v-test-only");
}

static int tcpm_pd_select_pdo(struct tcpm_port *port, int *sink_pdo,''')
edit('''		u32 pdo = port->source_caps[i];
		enum pd_pdo_type type = pdo_type(pdo);

		switch (type) {''','''		u32 pdo = port->source_caps[i];
		enum pd_pdo_type type = pdo_type(pdo);

		if (tcpm_fixed_5v_test_only(port) &&
		    (type != PDO_TYPE_FIXED || pdo_fixed_voltage(pdo) != 5000))
			continue;

		switch (type) {''')
for name in ('tcpm_pps_activate', 'tcpm_spr_avs_activate'):
    a = s.index('static int ' + name + '(struct tcpm_port *port, bool activate)\n{')
    j = s.index('	mutex_lock(&port->swap_lock);',a)
    k = s.index('	mutex_lock(&port->lock);\n',j)+len('	mutex_lock(&port->lock);\n')
    s = s[:k]+'''
	if (activate && tcpm_fixed_5v_test_only(port)) {
		mutex_unlock(&port->lock);
		mutex_unlock(&port->swap_lock);
		return -EOPNOTSUPP;
	}
'''+s[k:]
p = 'drivers/usb/typec/tcpm/tcpm.c'
(out / 'tcpm.c').write_text(s)
(out / 'tcpm-fixed-5v-guard.patch').write_text(
    'diff --git a/'+p+' b/'+p+'\n'+''.join(difflib.unified_diff(
    old.splitlines(True),s.splitlines(True),'a/'+p,'b/'+p)))
