from pathlib import Path
import sys,difflib
src,w,result=map(Path,sys.argv[1:])
base='sound/soc/qcom/qdsp6/'
dst=w/'qcom/qdsp6'
diffs=[]
def edit(name,changes):
 a=(src/base/name).read_text()
 b=a
 for old,new in changes:
  assert b.count(old)==1, (name,repr(old))
  b=b.replace(old,new)
 (dst/name).write_text(b)
 diffs.append('diff --git a/'+base+name+' b/'+base+name+'\n'+''.join(difflib.unified_diff(
    a.splitlines(keepends=True),b.splitlines(keepends=True),'a/'+base+name,'b/'+base+name)))
pro='void q6afe_tdm_port_prepare(struct q6afe_port *port, struct q6afe_tdm_cfg *cfg);'
args='struct q6afe_port *port, struct q6afe_tdm_cfg *cfg,\n\t\t\t\t  u16 data_out, u16 invert_sync, u16 data_delay'
edit('q6afe.h',[(pro,pro+'\nvoid q6afe_tdm_port_prepare_ctrl('+args+');')])
edit('q6afe.c',[
('''void q6afe_tdm_port_prepare(struct q6afe_port *port,
			     struct q6afe_tdm_cfg *cfg)''','void q6afe_tdm_port_prepare_ctrl('+args+')'),
('''	pcfg->tdm_cfg.nslots_per_frame = cfg->nslots_per_frame;

	pcfg->tdm_cfg.slot_width''','''	pcfg->tdm_cfg.nslots_per_frame = cfg->nslots_per_frame;
	pcfg->tdm_cfg.ctrl_data_out_enable = data_out;
	pcfg->tdm_cfg.ctrl_invert_sync_pulse = invert_sync;
	pcfg->tdm_cfg.ctrl_sync_data_delay = data_delay;
	pcfg->tdm_cfg.slot_width'''),
('EXPORT_SYMBOL_GPL(q6afe_tdm_port_prepare);','''EXPORT_SYMBOL_GPL(q6afe_tdm_port_prepare_ctrl);

void q6afe_tdm_port_prepare(struct q6afe_port *port, struct q6afe_tdm_cfg *cfg)
{
	q6afe_tdm_port_prepare_ctrl(port, cfg, 0, 0, 0);
}
EXPORT_SYMBOL_GPL(q6afe_tdm_port_prepare);''')])
old='''	case PRIMARY_TDM_RX_0 ... QUINARY_TDM_TX_7:
		q6afe_tdm_port_prepare(dai_data->port[dai->id],
					&dai_data->port_config[dai->id].tdm);
		break;'''
new='''	case PRIMARY_TDM_RX_0 ... QUINARY_TDM_TX_7: {
		const struct q6afe_dai_priv *priv = &dai_data->priv[dai->id];

		if (priv->data_out_enable > U16_MAX || priv->invert_sync > U16_MAX ||
		    priv->data_delay > U16_MAX)
			return -EINVAL;

		q6afe_tdm_port_prepare_ctrl(dai_data->port[dai->id],
					   &dai_data->port_config[dai->id].tdm,
					   priv->data_out_enable, priv->invert_sync,
					   priv->data_delay);
		break;
	}'''
# Verify the exact local type rather than relying on another branch's spelling.
import re
q=(src/base/'q6afe-dai.c').read_text()
m=re.search(r'struct (\w+)\s+priv\[AFE_PORT_MAX\];',q)
assert m, 'unexpected q6afe private type'
new=new.replace('struct q6afe_dai_priv', 'struct '+m.group(1))
edit('q6afe-dai.c',[(old,new)])
result.write_text(''.join(diffs))
