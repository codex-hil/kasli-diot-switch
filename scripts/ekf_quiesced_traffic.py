"""One fixed low-rate AF_XDP test for the proven quiesce transaction."""
import json,sys
from pathlib import Path
from afxdp_load_profiles import profile_values

def traffic_result(watch,base,probe,directory,lease,stop,profile="sanity"):
 values=profile_values(profile)
 directory=Path(directory);probe=Path(probe).resolve(strict=True)
 cmd=[sys.executable,str(Path(base)/'run_afxdp_single.py'),'--execute','--stable-snapshots','--src','enp23s0','--dst','enp21s0','--profile',profile,'--count',str(values['count']),'--size',str(values['size']),'--pps',str(values['pps']),'--probe',str(probe),'--directory',str(directory),'--lock-fd','0']
 r=watch(cmd,lease,90,grace=60,stop=stop)
 (directory.parent/'traffic-controller.log').write_text(r['output'])
 result=dict(**{'pass':False},profile=profile,configuration=values,scope='Finite profile sequence proof only',watch=r)
 if r['rc'] or r['timeout'] or r['interrupted'] or stop():return result
 try:
  j=json.loads((directory/'summary.json').read_text());rx=json.loads((directory/'receiver.json').read_text())
 except (OSError,ValueError) as exc:result['error']=str(exc);return result
 result['summary']=j
 good=(j.get('configuration')==values and j.get('status')=='PASS_SEQUENCE_TRIAL' and j.get('independent_xdp_empty') is True and j.get('independent_pcs_ready') is True and j.get('pktgen_absent_after') is True and j.get('measurement_scope','').startswith('Attached pool') and rx.get('status')=='PASS_SEQUENCES_NOT_THROUGHPUT' and rx.get('sequence_validation_pass') is True and rx.get('stable_snapshots',{}).get('ack_sent') is True)
 result['pass']=good;return result
