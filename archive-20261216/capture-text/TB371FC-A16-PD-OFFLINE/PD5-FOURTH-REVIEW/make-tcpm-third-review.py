import difflib
from pathlib import Path
import sys
oldp, v2, out = map(Path, sys.argv[1:])
old, s = oldp.read_text(), v2.read_text()

def inject(func, before, addition):
    global s
    at = s.index('static int '+func+'(')
    end = s.index('\n}', at)
    pos = s.index(before,at,end)
    s = s[:pos]+addition+s[pos:]

inject('tcpm_pd_send_request','\tret = tcpm_pd_build_request', '''
	/* Do not enter a contract that this board cannot enforce in hardware. */
	if (tcpm_fixed_5v_test_only(port) && !port->tcpc->set_current_limit)
		return -EOPNOTSUPP;

'''.lstrip('\n'))
inject('tcpm_pd_send_aug_supply_request','\tif (type == PD_PPS)', '''
	/* Last line of defense for retry, update and state-machine paths. */
	if (tcpm_fixed_5v_test_only(port))
		return -EOPNOTSUPP;

'''.lstrip('\n'))
inject('tcpm_psy_set_prop','\t/*', '''
	/* The qualification sink must not offer userspace power control. */
	if (tcpm_fixed_5v_test_only(port))
		return -EOPNOTSUPP;

'''.lstrip('\n'))
inject('tcpm_psy_prop_writeable','\tswitch (psp)', '''
	struct tcpm_port *port = power_supply_get_drvdata(psy);

	if (tcpm_fixed_5v_test_only(port))
		return 0;

'''.lstrip('\n'))
p = 'drivers/usb/typec/tcpm/tcpm.c'
(out/'tcpm.c').write_text(s)
(out/'tcpm-fixed-5v-third-review.patch').write_text(
    'diff --git a/'+p+' b/'+p+'\n'+''.join(difflib.unified_diff(
    old.splitlines(True),s.splitlines(True),'a/'+p,'b/'+p)))
