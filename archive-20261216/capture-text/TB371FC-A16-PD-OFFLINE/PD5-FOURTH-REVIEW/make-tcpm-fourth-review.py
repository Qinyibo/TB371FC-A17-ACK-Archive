import difflib
from pathlib import Path
import sys
base, previous, output = map(Path, sys.argv[1:])
old, s = base.read_text(), previous.read_text()
def insert(fn, anchor, content):
 global s
 i = s.index(fn)
 j = s.index('\n}', i)
 k = s.index(anchor,i,j)
 s = s[:k]+content+s[k:]
insert('struct tcpm_port *tcpm_register_port(', '\tport = devm_kzalloc', '''
	/* Reject before state-machine startup, avoiding reset/retry loops. */
	if (fwnode_property_read_bool(tcpc->fwnode, "lenovo,fixed-5v-test-only") &&
	    !tcpc->set_current_limit)
		return ERR_PTR(-EOPNOTSUPP);

'''.lstrip('\n'))
insert('static int tcpm_pd_set(', '\tmutex_lock(', '''
	/* Do not replace the qualification sink capabilities at runtime. */
	if (tcpm_fixed_5v_test_only(port))
		return -EOPNOTSUPP;

'''.lstrip('\n'))
ix = s.index('static int tcpm_pd_send_request(')
s = s[:ix]+'''static bool tcpm_fixed_5v_rdo_ok(const u32 *source_caps,
				 unsigned int count, u32 rdo)
{
	unsigned int index = rdo_index(rdo);
	u32 pdo;

	if (!index || index > count)
		return false;
	pdo = source_caps[index - 1];
	return pdo_type(pdo) == PDO_TYPE_FIXED &&
	       pdo_fixed_voltage(pdo) == 5000 &&
	       rdo_op_current(rdo) <= 500 && rdo_max_current(rdo) <= 500;
}

'''+s[ix:]
insert('static int tcpm_pd_send_request(', '\t/*\n\t * Relax', '''
	if (tcpm_fixed_5v_test_only(port) &&
	    !tcpm_fixed_5v_rdo_ok(port->source_caps, port->nr_source_caps, rdo))
		return -EINVAL;

'''.lstrip('\n'))
path='drivers/usb/typec/tcpm/tcpm.c'
(output/'tcpm.c').write_text(s)
(output/'tcpm-fixed-5v-fourth-review.patch').write_text('diff --git a/'+path+' b/'+path+'\n'+''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),'a/'+path,'b/'+path)))
